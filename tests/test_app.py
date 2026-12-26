"""Checks the app with a pretend model, so they run in seconds."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from data.test_questions import TEST
from infinity_app import accounts
from infinity_app.online import OnlineHandler
from infinity_app.server import App, serve
from infinity_bot.config import VERSION

WRITE_SCORES = ("import json,sys; from data.test_questions import TEST; "
                "print('step 1/2 loss 0.1 1.00s/step left 0.5min', flush=True); "
                "json.dump([{'ok': sys.argv[2] == 'good', 'group': t[0], 'questions': t[1]} for t in TEST], open(sys.argv[1], 'w'))")


class FakeBot:
    def __init__(self, adapter):
        self.adapter = adapter
        self.seen = []

    def stream(self, messages, context="", **options):
        self.seen.append((messages, context, options))
        if "weather" in messages[-1]["content"]:
            yield "step", {"name": "get_weather", "arguments": {"city": "Pune"}, "result": {"city": "Pune", "temperature_c": 25}}
        for word in ("Hello ", "there"):
            if "slow" in messages[-1]["content"]:
                time.sleep(0.3)
            yield "text", word


class AppTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.quality = "good"
        self.app = App(Path(self.folder.name), FakeBot, self.commands)
        self.server = serve(self.app, 0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.app.studio.stop()
        self.server.shutdown()
        self.server.server_close()
        self.app.store.db.close()
        self.folder.cleanup()

    def test_a_page_that_stops_listening_frees_infi(self):
        def endless(*args, **options):
            while True:
                yield "text", "word " * 20_000
        self.app.bot.stream = endless
        body = json.dumps({"text": "hello"}).encode()
        with patch.object(self.server.RequestHandlerClass, "timeout", 0.5), socket.create_connection(("127.0.0.1", self.port)) as line:
            line.sendall(b"POST /api/talk HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n%s" % (self.port, len(body), body))
            line.recv(100)  # it started, and now nobody reads on
            self.assertFalse(self.app.talking.acquire(blocking=False))
            self.assertTrue(self.app.talking.acquire(timeout=8))
            self.app.talking.release()

    def commands(self, lessons, out):
        test = [sys.executable, "-c", WRITE_SCORES, str(out / "scores.json"), self.quality]
        return [sys.executable, "-c", "import time; time.sleep(0.2)"], test

    def call(self, path, body=None, headers=None):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", None if body is None else json.dumps(body).encode(),
                                         {"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read().decode()

    def do(self, name, /, **body):
        status, text = self.call("/api/do/" + name, body)
        return status, json.loads(text)

    def talk(self, path="/api/talk", **body):
        status, text = self.call(path, body)
        return status, [json.loads(line) for line in text.splitlines()]

    def wait_for_training(self):
        for _ in range(200):
            job = json.loads(self.call("/api/state")[1])["job"]
            if job["state"] != "running":
                return job
            time.sleep(0.05)
        self.fail("training did not finish")

    def test_chat_is_streamed_and_saved(self):
        status, events = self.talk(text="hi")
        self.assertEqual(status, 200)
        self.assertEqual([e["type"] for e in events], ["chat", "text", "text", "done"])
        key = events[0]["id"]
        self.talk(chat=key, text="weather?")
        chat = json.loads(self.call(f"/api/chat/{key}")[1])
        self.assertEqual([m["text"] for m in chat["messages"]], ["hi", "Hello there", "weather?", "Hello there"])
        self.assertEqual(chat["messages"][3]["labels"], ["Checked the live weather in Pune"])
        self.talk("/api/again", chat=key)
        self.assertEqual(len(json.loads(self.call(f"/api/chat/{key}")[1])["messages"]), 4)
        self.assertTrue(self.app.bot.seen[-1][2]["sample"])
        self.assertEqual(json.loads(self.call("/api/search", {"text": "WEATHER"})[1]), [key])

    def test_one_answer_at_a_time_and_lock_is_freed(self):
        other = threading.Thread(target=self.talk, kwargs={"text": "slow"})
        other.start()
        time.sleep(0.15)
        self.assertEqual(self.talk(text="hi")[0], 409)
        other.join()
        self.assertEqual(self.talk(text="hi")[0], 200)
        self.assertEqual(self.talk(chat=999, text="hi")[0], 404)
        self.app.talk({"text": "never read"}).close()
        self.assertEqual(self.talk(text="hi")[0], 200)

    def test_memory_and_instructions_reach_the_model(self):
        self.do("add_memory", text="Lives in Pune")
        self.do("save_manner", text="Be brief.")
        state = self.do("save_project", name="Study", about="Give examples.")[1]
        self.talk(text="hi", project=state["projects"][-1]["id"])
        self.assertEqual(self.app.bot.seen[-1][1], "About the user: Lives in Pune.\nInstructions: Be brief. Give examples.")

    def test_projects_keep_their_chats_when_deleted(self):
        first, second = self.do("save_project", name="Study")[1]["projects"]
        self.talk(text="hi", project=second["id"])
        state = self.do("delete_project", id=second["id"])[1]
        self.assertEqual(state["chats"][0]["project"], first["id"])
        self.assertEqual(self.do("delete_project", id=first["id"])[0], 400)

    def correct(self, question="which colour is the sky"):
        key = self.talk(text=question)[1][0]["id"]
        return key, self.do("correct", id=key, index=1, answer="Blue.")

    def test_corrections_train_a_better_version(self):
        self.assertEqual(self.do("train")[0], 400)
        key, (status, state) = self.correct()
        self.assertEqual((status, state["lessons"][0]["a"]), (200, "Blue."))
        self.talk(chat=key, text="and now?")
        self.assertEqual(self.app.bot.seen[-1][0][1]["content"], "Blue.")
        self.assertEqual(self.do("train")[0], 200)
        self.assertEqual(self.do("train")[0], 400)
        job = self.wait_for_training()
        self.assertEqual((job["state"], job["of"], job["right"]), ("done", len(TEST), len(TEST)))
        state = json.loads(self.call("/api/state")[1])
        self.assertEqual(state["versions"], [VERSION, job["version"]])
        self.assertEqual((state["version"], state["lessons"][0]["version"]), (job["version"], job["version"]))
        self.assertEqual(self.do("use_version", version=VERSION)[1]["version"], VERSION)

    def test_worse_version_is_thrown_away(self):
        self.quality = "bad"
        self.correct(TEST[0][1][0])  # a test question that was taught is left out of the comparison
        self.do("train")
        job = self.wait_for_training()
        self.assertEqual((job["state"], job["of"]), ("rejected", len(TEST) - 1))
        state = json.loads(self.call("/api/state")[1])
        self.assertEqual((state["versions"], state["lessons"][0].get("version")), ([VERSION], None))

    def test_training_can_be_stopped(self):
        self.app.studio.commands = lambda lessons, out: ([sys.executable, "-c", "import time; time.sleep(30)"], [])
        self.correct()
        self.do("train")
        time.sleep(0.3)
        self.assertEqual(self.do("stop_training")[1]["job"]["state"], "stopped")
        self.app.studio.process.wait(5)

    def test_live_answers_cannot_be_corrected(self):
        key = self.talk(text="weather")[1][0]["id"]
        self.assertEqual(self.do("correct", id=key, index=1, answer="x")[0], 400)

    def test_other_websites_are_refused(self):
        self.assertEqual(self.call("/api/state", headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.call("/api/state", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.call("/api/do/add_memory", {"text": "x"}, {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("/../train.py")[0], 404)
        self.assertEqual(self.call("/")[0], 200)

    def test_online_version_keeps_everything_in_the_browser(self):
        bot = FakeBot(None)
        server = serve((bot, threading.Lock()), 0, handler=OnlineHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        local, self.port = self.port, server.server_address[1]
        try:
            status, reply = self.do("add_memory", text="Lives in Pune", docs=[])
            self.assertEqual((status, reply["value"]["online"], reply["value"]["memories"][0]["text"]), (200, True, "Lives in Pune"))
            events = self.talk(text="hi", docs=reply["docs"])[1]
            self.assertEqual([e["type"] for e in events], ["chat", "text", "text", "done", "saved"])
            self.assertEqual(bot.seen[0][1], "About the user: Lives in Pune.")
            docs = reply["docs"] + events[-1]["docs"]
            chat = json.loads(self.call(f"/api/chat/{events[0]['id']}", {"docs": docs})[1])["value"]
            self.assertEqual(chat["messages"][1]["text"], "Hello there")
            self.assertEqual(json.loads(self.call("/api/state", {"docs": []})[1])["value"]["chats"], [])
            self.assertEqual(self.do("train", docs=docs)[0], 400)
            self.assertEqual(self.call("/api/state", {"docs": [{"id": "x"}]})[0], 400)
            self.assertEqual(self.call("/api/state")[0], 404)
            self.assertEqual(self.call("/api/state", {}, {"Origin": "https://evil.example"})[0], 403)
            self.assertIn("<html data-online", self.call("/")[1])
        finally:
            self.port = local
            server.shutdown()
            server.server_close()

    def test_code_page_and_its_files_are_served(self):
        for path in ("/code", "/code.js", "/site.js", "/intent.js", "/motion.js", "/stage.html", "/mic.js", "/fonts/figtree.woff2"):
            self.assertEqual(urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}").status, 200)

    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_only_a_request_for_a_website_starts_a_design(self):
        done = subprocess.run(["node", str(Path(__file__).with_name("intent.js"))], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_talk_on_the_code_page_is_answered_but_not_saved(self):
        def ask(messages):
            request = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/reply", json.dumps({"messages": messages}).encode(), {"Content-Type": "application/json"})
            return [json.loads(line) for line in urllib.request.urlopen(request)]

        events = ask([{"role": "assistant", "text": "x"}, {"role": "user", "text": "hello"}])
        self.assertEqual("".join(e.get("text", "") for e in events), "Hello there")
        self.assertEqual(self.app.bot.seen[-1][0], [{"role": "user", "content": "hello"}])
        self.assertEqual((self.app.store.all("chat"), self.app.talking.locked()), ([], False))
        self.assertEqual(self.call("/api/reply", {"messages": []})[0], 400)

    def test_plans_are_streamed_and_free_the_lock(self):
        self.app.bot.plan = lambda *args, **options: (x for x in [("line", ("name", "Loha")), ("plan", "name: Loha")])
        for _ in range(2):
            request = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/plan", b'{"brief": "A gym"}', {"Content-Type": "application/json"})
            events = [json.loads(line) for line in urllib.request.urlopen(request)]
            self.assertEqual([e["type"] for e in events], ["line", "plan", "done"])
        self.assertFalse(self.app.talking.locked())

    def test_code_is_streamed_and_shown_in_a_sealed_page(self):
        self.app.bot.write = lambda *args, **options: (x for x in [("text", "<html>"), ("code", "<html></html>")])
        for _ in range(2):  # the second one only works if the first freed the lock
            request = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/write", b'{"brief": "A gym"}', {"Content-Type": "application/json"})
            with urllib.request.urlopen(request) as answer:
                self.assertEqual([json.loads(line)["type"] for line in answer], ["text", "code", "done"])
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/draft.html") as page:
            self.assertIn("sandbox allow-scripts; default-src 'none'", page.headers["Content-Security-Policy"])

    def test_publishing_only_touches_infis_own_projects(self):
        calls = []

        class Answer:
            def __init__(self, status, value):
                self.status_code, self.ok, self.value, self.text = status, status < 400, value, ""

            def json(self):
                return self.value

        def fake(method, url, **options):
            calls.append((method, url.split("vercel.com")[1], options.get("json"), options["headers"]))
            if "/projects/" in url:
                return Answer(404, {})
            return Answer(200, {"id": "d", "readyState": "READY", "url": "x", "alias": ["long-name.vercel.app", "a.vercel.app"]})

        with patch.dict(os.environ, {"VERCEL_TOKEN": "secret-key"}), patch("requests.request", fake):
            body = {"name": "Crumb Yard", "files": {"index.html": "<p>", "fonts/figtree.woff2": ""}, "project": "someone-elses-project"}
            status, text = self.call("/api/publish", body)
            self.assertEqual((status, json.loads(text)["address"]), (200, "https://a.vercel.app"))
            self.assertTrue(calls[1][2]["name"].startswith("infi-site-crumb-yard-"))
            self.assertNotIn("someone-elses-project", json.dumps([c[:3] for c in calls]))
            self.assertNotIn("secret-key", text + self.call("/api/accounts", {})[1])
            self.assertEqual(self.call("/api/publish", {**body, "files": {"index.html": "", "../x.js": ""}})[0], 400)
        with patch.dict(os.environ, {"VERCEL_TOKEN": ""}):
            self.assertEqual(self.call("/api/publish", body)[0], 501)

    def test_fixes_go_to_a_new_branch(self):
        calls = []

        def fake(method, path, **options):
            calls.append((method, path, options.get("json")))
            value = {"default_branch": "main", "object": {"sha": "s"}, "tree": {"sha": "t"}, "sha": "n", "html_url": "https://github.com/a/b/pull/1"}
            return type("Answer", (), {"ok": True, "json": lambda self: value})()

        with patch.object(accounts, "github", fake):
            self.assertEqual(accounts.send_fix("a", "b", [{"file": "x.css", "text": "y"}], 1)["address"], "https://github.com/a/b/pull/1")
        writes = [(path, body) for method, path, body in calls if method != "GET"]
        self.assertEqual([p.split("/a/b")[1] for p, _ in writes], ["/git/trees", "/git/commits", "/git/refs", "/pulls"])
        self.assertTrue(writes[2][1]["ref"].startswith("refs/heads/infi/fix-"))

    def test_bad_input_is_explained(self):
        self.assertEqual(self.talk(text="  ")[0], 400)
        self.assertEqual(self.talk(text="x" * 9000)[0], 400)
        self.assertEqual(self.do("nonsense")[0], 404)


if __name__ == "__main__":
    unittest.main()
