"""Model versions, their scores, and training new ones from the user's corrections."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading

from data.test_questions import TEST
from evaluate import simplify
from infinity_bot.config import ADAPTER_DIR, ROOT, VERSION

BASE_SCORES = ROOT / "data" / "base_scores.json"
GROUPS = {"chat": "Small talk", "identity": "Knows who it is", "time": "Time and date", "weather": "Weather in a city",
          "ask city": "Asks for a missing city", "follow-up": "Follow-up messages", "knowledge": "Basic facts",
          "honesty": "Admits what it can't know", "memory": "Uses its memory", "library": "Looks up facts", "sums": "Sums"}
ABOUT = {"1.2": "The simplest. Small talk, the time and the weather", "2": "Knows more. Looks up facts and works out sums", "3": "Reads web pages and writes websites in code", "4": "The newest. Makes the exact changes you ask for, and answers more everyday questions"}
STEP = re.compile(r"^step (\d+)/(\d+) .* left ([\d.]+)min", re.M)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Studio:
    def __init__(self, store, folder, on_new_version, commands=None, first=ADAPTER_DIR):
        self.store, self.folder, self.on_new_version, self.first = store, folder, on_new_version, first
        self.commands = commands or self._commands
        self.lock = threading.Lock()
        self.process = None
        self.job = {"state": "idle"}
        shutil.rmtree(folder / "candidate", ignore_errors=True)  # left over if the app was closed mid-training

    # ---- versions
    def versions(self):
        """Version number -> adapter folder, oldest first."""
        found = {VERSION: self.first}
        for path in self.folder.glob("*/scores.json"):
            if re.fullmatch(r"\d+(\.\d+)?", path.parent.name):
                found[path.parent.name] = path.parent
        return dict(sorted(found.items(), key=lambda item: [int(n) for n in item[0].split(".")]))

    def levels(self):
        """What each version is good for, and its score in the test."""
        out = {}
        for version in self.versions():
            marks = self.report(version)
            out[version] = {"about": ABOUT.get(version, "Trained from your corrections"), "right": marks["right"], "of": marks["of"]}
        return out

    def active(self):
        wanted = self.store.settings().get("version")
        return wanted if wanted in self.versions() else VERSION

    def report(self, version):
        """Score per skill, next to the untrained model."""
        now, base = read_json(self.versions()[version] / "scores.json"), read_json(BASE_SCORES)
        skills = []
        for group, name in GROUPS.items():
            mine = [r["ok"] for r in now if r["group"] == group]
            before = [r["ok"] for r in base if r["group"] == group]
            skills.append({"name": name, "was": sum(before), "now": sum(mine), "of": len(mine)})
        return {"version": version, "skills": skills, "right": sum(s["now"] for s in skills),
                "was": sum(s["was"] for s in skills), "of": sum(s["of"] for s in skills)}

    # ---- training
    def _commands(self, lessons, out):
        python = [sys.executable, "-u"]
        return ([*python, "train.py", "--lessons", str(lessons), "--out", str(out)],
                [*python, "evaluate.py", "--adapter", str(out), "--save", str(out / "scores.json")])

    def start(self):
        with self.lock:
            if self.job["state"] == "running":
                return "Training is already running."
            lessons = self.store.all("lesson")
            if not any(not l.get("version") for l in lessons):
                return "Correct an answer in chat first, so there is something new to learn."
            major, minor = (list(self.versions())[-1] + ".0").split(".")[:2]
            target = f"{major}.{int(minor) + 1}"
            self.job = {"state": "running", "version": target, "step": 0, "total": 0, "minutes": None, "phase": "Getting ready"}
        threading.Thread(target=self._run, args=(target, lessons), daemon=True).start()
        return None

    def stop(self):
        with self.lock:
            if self.job["state"] == "running":
                self.job = {"state": "stopped", "version": self.job["version"]}
            process = self.process
        if process and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM) if os.name == "posix" else process.terminate()
            except ProcessLookupError:
                pass

    def _progress(self, **changes):
        with self.lock:
            if self.job["state"] == "running":
                self.job = {**self.job, **changes}

    def _launch(self, command, log):
        """Run one command, following its progress. Returns True if it worked and was not stopped."""
        with self.lock:
            if self.job["state"] != "running":
                return False
            self.process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                            text=True, encoding="utf-8", errors="replace",
                                            start_new_session=os.name == "posix")
        for line in self.process.stdout:
            log.write(line)
            log.flush()
            match = STEP.match(line)
            if match:
                self._progress(phase="Learning", step=int(match[1]), total=int(match[2]), minutes=float(match[3]))
        self.process.stdout.close()
        return self.process.wait() == 0 and self.job["state"] == "running"

    def _run(self, target, lessons):
        out = self.folder / "candidate"
        try:
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            lesson_file = self.folder / "lessons.json"
            lesson_file.write_text(json.dumps([{"q": l["q"], "a": l["a"]} for l in lessons]), encoding="utf-8")
            train, test = self.commands(lesson_file, out)
            with open(self.folder / "training.log", "w", encoding="utf-8") as log:
                ok = self._launch(train, log)
                if ok:
                    self._progress(phase="Taking its test", minutes=None)
                    ok = self._launch(test, log)
            if self.job["state"] == "stopped":
                return
            if not ok:
                self._finish(state="failed")
                return
            self._judge(target, lessons, out)
        except Exception as error:
            print("training failed:", error, file=sys.stderr)
            self._finish(state="failed")
        finally:
            shutil.rmtree(out, ignore_errors=True)

    def _judge(self, target, lessons, out):
        """Keep the new version only if it does at least as well as the current one."""
        taught = {simplify(l["q"]) for l in lessons}
        # A question the user taught it directly is no longer a fair test, so leave it out for both.
        fair = [i for i, t in enumerate(TEST) if not any(simplify(q) in taught for q in t[1])]
        current = self.active()
        new, old = read_json(out / "scores.json"), read_json(self.versions()[current] / "scores.json")
        new_right, old_right = (sum(rows[i]["ok"] for i in fair) for rows in (new, old))
        result = {"right": new_right, "previous": old_right, "of": len(fair), "current": current}
        if new_right < old_right:
            self._finish(state="rejected", **result)
            return
        shutil.move(out, self.folder / target)
        self.on_new_version(target)
        for lesson in lessons:
            if not lesson.get("version"):
                self.store.update("lesson", lesson["id"], version=target)
        self._finish(state="done", **result)

    def _finish(self, **changes):
        with self.lock:
            if self.job["state"] == "running":
                self.job = {"version": self.job["version"], **changes}
