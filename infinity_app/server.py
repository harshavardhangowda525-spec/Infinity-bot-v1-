"""The Infinity app and its web server, which only this computer can reach."""
import json
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from infinity_bot import names
from infinity_bot.config import MODEL_NAME, ROOT, build_context
from infinity_bot.talk import for_reading, tool_call_message

from . import accounts, listen, repair
from .problem import Problem
from .store import Store
from .studio import Studio

WEB = ROOT / "web"
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/code": ("code.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8"),
         "/style.css": ("style.css", "text/css; charset=utf-8"), "/geist.woff2": ("geist.woff2", "font/woff2")}
for _name in ("code.js", "mic.js", "code.css", "site.js", "motion.js", "intent.js", "stage.js", "stage.html", "written.js", "draft.html"):
    FILES["/" + _name] = (_name, {"js": "text/javascript", "css": "text/css", "html": "text/html"}[_name.split(".")[1]] + "; charset=utf-8")
for _font in (WEB / "fonts").glob("*.woff2"):
    FILES["/fonts/" + _font.name] = ("fonts/" + _font.name, "font/woff2")
MAX_TEXT = 8_000  # characters: more than 1,000 words
POLICY = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'"
# Websites that Infi wrote run in a sealed frame: their scripts can't reach this app, its data or the internet.
SEALED = "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; frame-src 'self'; frame-ancestors 'self'"


def clean(value, what, limit=MAX_TEXT):
    text = value.strip() if isinstance(value, str) else ""
    if not text:
        raise Problem(f"{what} is empty.")
    if len(text) > limit:
        raise Problem(f"{what} is too long. Keep it under {limit:,} characters.")
    return text


def step_label(step):
    """What the bot did, in words."""
    if step["name"] == "news":
        return "Checked today's news"
    if step["name"] == "look_up":
        title = step["result"].get("title")
        if step["result"].get("source"):
            return f"Searched the internet and read about {title}"
        return f"Read about {title} in the library" if title else "Looked in the library, but found nothing"
    if step["name"] == "calculate":
        return "Couldn't work out the sum" if "error" in step["result"] else f"Worked out {step['arguments'].get('expression', 'the sum')}"
    city, result = step["result"].get("city") or step["arguments"].get("city"), step["result"]
    where = f" in {city}" if city else ""
    if result.get("error") == "city not found":
        return f"Couldn't find {city}"
    if "error" in result:
        return "Couldn't reach the live service"
    return f"Checked the live weather{where}" if step["name"] == "get_weather" else f"Checked the clock{where}"


def for_model(messages):
    """Saved chat -> the messages the model reads. Corrections replace the wrong answers."""
    out = []
    for m in messages:
        for step in m.get("steps", []):
            if step["name"] == "news":
                continue  # the headlines are in the answer itself
            out += [tool_call_message(step["name"], step["arguments"]),
                    {"role": "tool", "content": json.dumps(for_reading(step["result"]), ensure_ascii=False)}]
        out.append({"role": m["role"], "content": m.get("lesson") or m["text"]})
    return out


class App:
    online = False
    patience = 0  # seconds to wait while another answer is being written
    longest = 0  # seconds that writing code may take in one go; 0 means no limit

    def __init__(self, folder, load_bot, commands=None):
        folder.mkdir(parents=True, exist_ok=True)
        self.store = Store(folder / "infinity.db")
        self.load_bot = load_bot
        self.studio = Studio(self.store, folder / "versions", self.use_version, commands)
        self.talking = threading.Lock()  # the computer can only write one answer at a time
        self.bot = None
        self.first_project()
        self.use_version(self.studio.active())

    def first_project(self):
        if not self.store.all("project"):
            self.store.add("project", {"name": "General", "about": ""})

    def use_version(self, version):
        path = self.studio.versions().get(version)
        if not path:
            raise Problem("That version doesn't exist.", 404)
        self.bot = self.load_bot(path)
        self.store.set(version=version)

    # ---- reading
    def state(self):
        settings, active = self.store.settings(), self.studio.active()
        return {"online": self.online, "model": MODEL_NAME, "version": active, "versions": list(self.studio.versions()), "levels": self.studio.levels(),
                "chats": [{k: c.get(k) for k in ("id", "title", "project")} for c in self.store.all("chat", True)],
                "projects": self.store.all("project"), "lessons": self.store.all("lesson"),
                "memories": self.store.all("memory"), "manner": settings.get("manner", ""),
                "report": self.studio.report(active), "job": self.studio.job}

    def chat(self, key):
        chat = self.store.get("chat", key)
        if not chat:
            raise Problem("That chat no longer exists.", 404)
        for m in chat["messages"]:
            m["labels"] = [step_label(s) for s in m.get("steps", [])]
        return chat

    def search(self, words):
        words = words.lower().strip()
        return [c["id"] for c in self.store.all("chat", True)
                if words in " ".join([c["title"], *(m.get("lesson") or m["text"] for m in c["messages"])]).lower()]

    # ---- talking
    def talk(self, data, again=False):
        """Yields events for the page: chat, step, text, done or error."""
        text = None if again else clean(data.get("text"), "Your message")
        if not self.talking.acquire(timeout=self.patience):
            raise Problem("Infi is still answering. Wait for it to finish.", 409)
        try:
            key = data.get("chat")
            if key:
                chat = self.store.get("chat", key)
                if not chat:
                    raise Problem("That chat no longer exists.", 404)
                messages = chat["messages"]
            elif again:
                raise Problem("There is no answer to try again.")
            else:
                projects = [p["id"] for p in self.store.all("project")]
                project = data.get("project") if data.get("project") in projects else projects[0]
                title = " ".join(text.split())
                chat = {"title": title if len(title) <= 48 else title[:47] + "…", "project": project}
                messages = []
            if again:
                # The last answer may be missing if it was stopped before the first word.
                messages = messages[:-1] if messages[-1]["role"] == "assistant" else messages
            else:
                messages = messages + [{"role": "user", "text": text}]
            if key:
                self.store.update("chat", key, messages=messages)
            else:
                key = self.store.add("chat", {**chat, "messages": messages})
            project = self.store.get("project", chat["project"]) or {}
            manner = " ".join(filter(None, [self.store.settings().get("manner", ""), project.get("about", "")]))
            memory = None if again else self.learn_name(messages)
            context = build_context([m["text"] for m in self.store.all("memory")], manner)
            stream = self.bot.stream(for_model(messages), context, zone=data.get("zone"),
                                     live=data.get("live") is not False, sample=again)
        except BaseException:
            self.talking.release()
            raise
        events = self._answer(key, messages, stream, memory)
        next(events)  # step inside, so that closing it always frees the lock
        return events

    def learn_name(self, messages):
        """Keeps the name someone tells, in place of an older one. Gives back which memory it is."""
        before = messages[-2]["text"] if len(messages) > 1 else ""
        name = names.told(messages[-1]["text"], before)
        if not name:
            return None
        for m in self.store.all("memory"):
            if m["text"].startswith("My name is "):
                self.store.update("memory", m["id"], text=f"My name is {name}")
                return m["id"]
        return self.store.add("memory", {"text": f"My name is {name}"})

    def _answer(self, key, messages, stream, memory=None):
        answer, steps = "", []
        try:
            yield None
            yield {"type": "chat", "id": key}
            if memory:
                yield {"type": "memory", "id": memory}
            for kind, value in stream:
                if kind == "step":
                    steps.append(value)
                    yield {"type": "step", "label": step_label(value), "step": value}
                else:
                    answer += value
                    yield {"type": "text", "text": value}
            yield {"type": "done"}
        finally:
            stream.close()
            if answer.strip():
                self.store.update("chat", key, messages=messages + [
                    {"role": "assistant", "text": answer.strip(), "steps": steps}])
            self.talking.release()

    # ---- the Code page
    def plan(self, data):
        """Plans a website, or changes the plan of one. The page keeps the plan and draws the site."""
        brief = clean(data.get("brief"), "Your message")
        current = str(data.get("plan") or "")[:6_000]
        change = clean(data.get("change"), "Your message", 600) if current else ""
        if not self.talking.acquire(timeout=self.patience):
            raise Problem("Infi is still busy. Wait for it to finish.", 409)
        events = self._planning(self.bot.plan(brief, current, change, data.get("whole") is not False, sample=data.get("again") is True))
        next(events)  # step inside, so that closing it always frees the lock
        return events

    def write(self, data):
        """Writes a website in code: the homepage, then its other pages, and changes. The page keeps the code."""
        until = time.monotonic() + self.longest if self.longest else None
        brief = clean(data.get("brief"), "Your message")
        code = str(data.get("code") or "")[:20_000]
        page = clean(data.get("page"), "The page name", 60) if code and data.get("page") else ""
        change = clean(data.get("change"), "Your message", 2_000) if code and not page else ""
        if not self.talking.acquire(timeout=self.patience):
            raise Problem("Infi is still busy. Wait for it to finish.", 409)
        events = self._planning(self.bot.write(brief, code, page, change, sample=data.get("again") is True,
                                               begun=str(data.get("begun") or "")[:20_000], until=until))
        next(events)
        return events

    def _planning(self, stream):
        try:
            yield None
            for kind, value in stream:
                yield {"type": kind, "part": value[0], "text": value[1]} if kind == "line" else {"type": kind, "text": value}
            yield {"type": "done"}
        finally:
            stream.close()
            self.talking.release()

    def reply(self, data):
        """Ordinary talk on the Code page. Nothing is saved here: the page keeps it."""
        said = data.get("messages")
        if not isinstance(said, list) or not said or not all(isinstance(m, dict) and m.get("role") in ("user", "assistant") for m in said):
            raise Problem("There is no message to answer.")
        messages = [{"role": m["role"], "content": clean(m.get("text"), "A message")} for m in said[-8:]]
        while messages and messages[0]["role"] != "user":
            messages.pop(0)
        if not messages or messages[-1]["role"] != "user":
            raise Problem("There is no message to answer.")
        context = build_context([m["text"] for m in self.store.all("memory")], self.store.settings().get("manner", ""))
        if not self.talking.acquire(timeout=self.patience):
            raise Problem("Infi is still busy. Wait for it to finish.", 409)
        events = self._replying(self.bot.stream(messages, context, zone=data.get("zone")))
        next(events)  # step inside, so that closing it always frees the lock
        return events

    def _replying(self, stream):
        try:
            yield None
            for kind, value in stream:
                yield {"type": "step", "label": step_label(value)} if kind == "step" else {"type": "text", "text": value}
            yield {"type": "done"}
        finally:
            stream.close()
            self.talking.release()

    def hear(self, data):
        with self.talking:
            return {"text": listen.write_down(data.get("sound"))}

    def repair(self, data):
        return repair.check(clean(data.get("repo"), "The repository", 200), str(data.get("problem") or "")[:600], send=data.get("send") is True)

    # ---- changing things
    def act(self, name, data):
        store, key = self.store, data.get("id")
        if name == "correct":
            answer = clean(data.get("answer"), "The right answer", 600)
            chat, i = self.chat(key), data.get("index")
            messages = chat["messages"]
            if not isinstance(i, int) or not 0 < i < len(messages) or messages[i]["role"] != "assistant":
                raise Problem("That answer can't be corrected.")
            if messages[i].get("steps"):
                raise Problem("That answer came from live data, so there is nothing to teach.")
            question = messages[i - 1]["text"]
            messages[i]["lesson"] = answer
            for m in messages:
                m.pop("labels", None)
            store.update("chat", key, messages=messages)
            same = next((l for l in store.all("lesson") if l["q"] == question), None)
            if same:
                store.update("lesson", same["id"], a=answer, version=None)
            else:
                store.add("lesson", {"q": question, "a": answer})
        elif name == "delete_lesson":
            store.delete("lesson", key)
        elif name == "add_memory":
            store.add("memory", {"text": clean(data.get("text"), "The memory", 200)})
        elif name == "delete_memory":
            store.delete("memory", key)
        elif name == "save_manner":
            store.set(manner=str(data.get("text") or "").strip()[:500])
        elif name == "rename_chat":
            store.update("chat", key, title=clean(data.get("text"), "The name", 80))
        elif name == "delete_chat":
            store.delete("chat", key)
        elif name == "save_project":
            fields = {"name": clean(data.get("name"), "The project name", 60), "about": str(data.get("about") or "").strip()[:500]}
            if not key:
                store.add("project", fields)
            elif not store.update("project", key, **fields):
                raise Problem("That project no longer exists.", 404)
        elif name == "delete_project":
            rest = [p["id"] for p in store.all("project") if p["id"] != key]
            if not rest:
                raise Problem("Keep at least one project.")
            for chat in store.all("chat"):
                if chat["project"] == key:
                    store.update("chat", chat["id"], project=rest[0])
            store.delete("project", key)
        elif name == "train":
            problem = self.studio.start()
            if problem:
                raise Problem(problem)
        elif name == "stop_training":
            self.studio.stop()
        elif name == "use_version":
            self.use_version(str(data.get("version")))
        else:
            raise Problem("Unknown action.", 404)
        return self.state()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    app = None
    max_body = 3_500_000
    timeout = 60  # a page that stopped listening must not keep Infi busy

    def log_message(self, *args):
        pass

    def allowed(self):
        """Only pages served by this app may talk to it, not other websites open in the browser."""
        port = self.server.server_address[1]
        hosts = {f"localhost:{port}", f"127.0.0.1:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or urlsplit(origin).netloc in hosts)

    def head(self, status, kind, length=None, policy=POLICY):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", policy)
        if length is None:
            self.send_header("Transfer-Encoding", "chunked")
        else:
            self.send_header("Content-Length", str(length))
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()

    def send(self, value, status=200):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.head(status, "application/json; charset=utf-8", len(body))
        self.wfile.write(body)

    def guarded(self, work):
        try:
            if not self.allowed():
                raise Problem("Open Infinity at its own address.", 403)
            work()
        except Problem as problem:
            self.close_connection = True  # part of the request may be unread
            self.send({"error": str(problem)}, problem.status)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True
        except Exception:
            traceback.print_exc()
            self.close_connection = True
            self.send({"error": "Something went wrong. Please try again."}, 500)

    def do_GET(self):
        self.guarded(self.get)

    def do_POST(self):
        self.guarded(self.post)

    def page(self, name):
        return (WEB / name).read_bytes()

    def get(self):
        path = urlsplit(self.path).path
        if path in FILES:
            name, kind = FILES[path]
            body = self.page(name)
            self.head(200, kind, len(body), SEALED if name == "draft.html" else POLICY)
            self.wfile.write(body)
        elif path.startswith("/api/") and self.app:
            self.answer(self.app, path, {})
        else:
            raise Problem("Not found.", 404)

    def body(self):
        if self.headers.get_content_type() != "application/json":
            raise Problem("Send JSON.", 415)
        length = int(self.headers.get("Content-Length") or 0)
        if length > self.max_body:
            raise Problem("That's too long.", 413)
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            raise Problem("Send JSON.") from None
        if not isinstance(data, dict):
            raise Problem("Send JSON.")
        return data

    def post(self):
        self.answer(self.app, urlsplit(self.path).path, self.body())

    def answer(self, app, path, data):
        if self.command == "GET" or path == "/api/state" or path.startswith("/api/chat/"):
            self.send(self.read(app, path))
        elif path in ("/api/talk", "/api/again"):
            self.stream(app.talk(data, again=path == "/api/again"))
        elif path == "/api/plan":
            self.stream(app.plan(data))
        elif path == "/api/write":
            self.stream(app.write(data))
        elif path == "/api/reply":
            self.stream(app.reply(data))
        elif path == "/api/hear":
            self.send(app.hear(data))
        elif path == "/api/accounts":
            self.send(accounts.ready())
        elif path == "/api/repositories":
            self.send(accounts.repositories())
        elif path == "/api/publish":
            self.send(accounts.publish(data.get("name"), data.get("files"), str(data.get("project") or "")))
        elif path == "/api/repair":
            self.send(app.repair(data))
        elif path == "/api/search":
            self.send(app.search(str(data.get("text") or "")))
        elif path.startswith("/api/do/"):
            self.send(app.act(path[8:], data))
        else:
            raise Problem("Not found.", 404)

    def read(self, app, path):
        if path == "/api/state":
            return app.state()
        if path.startswith("/api/chat/") and path[10:].isdecimal():
            return app.chat(int(path[10:]))
        raise Problem("Not found.", 404)

    def line(self, event):
        body = json.dumps(event, ensure_ascii=False).encode() + b"\n"
        self.wfile.write(b"%x\r\n%s\r\n" % (len(body), body))
        self.wfile.flush()

    def stream(self, events):
        """One JSON object per line, sent as soon as it is ready."""
        self.close_connection = True
        try:
            self.head(200, "application/x-ndjson; charset=utf-8")
            try:
                for event in events:
                    self.line(event)
            except OSError:
                raise
            except Exception:
                traceback.print_exc()
                self.line({"type": "error", "text": "Something went wrong while answering. Please try again."})
            self.wfile.write(b"0\r\n\r\n")
        except OSError:
            pass  # the page was closed or Stop was pressed
        finally:
            events.close()


def serve(app, port, address="127.0.0.1", handler=Handler):
    server = ThreadingHTTPServer((address, port), type("Handler", (handler,), {"app": app}))
    server.daemon_threads = True
    return server


def run(port=8765, open_page=True):
    print("Loading Infi...", flush=True)
    from infinity_bot.bot import Bot
    app = App(ROOT / "user_data", Bot)
    try:
        server = serve(app, port)
    except OSError:
        sys.exit(f"Port {port} is busy. Try: python start.py --port {port + 1}")
    address = f"http://localhost:{port}"
    print(f"Infinity is ready at {address}\nPress Ctrl+C to stop.", flush=True)
    if open_page:
        import webbrowser
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.studio.stop()
