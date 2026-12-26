"""The app on a web server. The server keeps nothing: the browser stores the data and sends it along."""
import gc
import os
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from infinity_bot.config import ROOT, VERSION

from .server import App, Handler, Problem, serve
from .store import Store
from .studio import Studio

DEPLOY = ROOT / "deploy"  # holds the scores of the shrunken model
OLDER = ROOT / "model" / "older"  # the versions before it, each with its scores


class LazyBot:
    """Loads the model in the background, so the page opens straight away."""

    def __init__(self, load):
        self.bot = self.seconds = None
        self.thread = threading.Thread(target=self._load, args=(load,), daemon=True)
        self.thread.start()

    def _load(self, load):
        start = time.monotonic()
        self.bot = load()
        self.seconds = round(time.monotonic() - start, 2)
        print(f"Model ready in {self.seconds}s", flush=True)

    def stream(self, *args, **options):
        self.thread.join()
        yield from self.bot.stream(*args, **options)

    def plan(self, *args, **options):
        self.thread.join()
        yield from self.bot.plan(*args, **options)

    def write(self, *args, **options):
        self.thread.join()
        yield from self.bot.write(*args, **options)


class Shelf:
    """All versions of the model. Only one fits in memory, so another one is loaded when it is asked for."""

    def __init__(self, load, newest):
        self.load, self.newest, self.now = load, newest, newest
        self.lazy = LazyBot(lambda: load(newest))

    def take(self, version):
        """Only while holding the lock that lets one answer be written at a time."""
        if version != self.now:
            self.lazy.thread.join()
            self.lazy.bot = None  # make room first
            gc.collect()
            self.now, self.lazy = version, LazyBot(lambda: self.load(version))
        return self.lazy

    def at(self, version):
        return Taken(self, version)


class Taken:
    def __init__(self, shelf, version):
        self.shelf, self.version = shelf, version

    def stream(self, *args, **options):
        yield from self.shelf.take(self.version).stream(*args, **options)

    def plan(self, *args, **options):
        yield from self.shelf.take(self.shelf.newest).plan(*args, **options)

    def write(self, *args, **options):  # only the newest one can
        yield from self.shelf.take(self.shelf.newest).write(*args, **options)


class OnlineApp(App):
    """The normal app, living for one request, filled with the data the browser sent."""
    online = True
    patience = 60
    longest = 240  # the server cuts every answer off after 300 seconds, and the last steps need some room

    def __init__(self, docs, bot, talking):
        self.store = Store(":memory:")
        try:
            self.store.load(docs)
        except (KeyError, TypeError, ValueError, AttributeError):
            raise Problem("Your saved data couldn't be read.") from None
        self.studio = Studio(self.store, OLDER, None, first=DEPLOY)
        self.bot, self.talking = bot.at(self.studio.active()) if hasattr(bot, "at") else bot, talking
        self.first_project()

    def act(self, name, data):
        if name in ("train", "stop_training"):
            raise Problem("Training needs a bigger computer than this link runs on.")
        if name == "use_version":  # the browser remembers it
            if data.get("version") not in self.studio.versions():
                raise Problem("That version doesn't exist.", 404)
            self.store.set(version=data["version"])
            return self.state()
        return super().act(name, data)

    def talk(self, data, again=False):
        events = self._with_docs(super().talk(data, again))
        next(events)  # step inside, so that closing it always closes the answer too
        return events

    def _with_docs(self, events):
        try:
            yield None
            for event in events:
                if event["type"] == "memory":
                    event = {**event, "docs": self._chat_doc(event["id"])}
                if event["type"] == "chat":
                    key = event["id"]
                    event = {**event, "docs": self._chat_doc(key)}
                yield event
            yield {"type": "saved", "docs": self._chat_doc(key)}
        finally:
            events.close()

    def _chat_doc(self, key):
        return [doc for doc in self.store.dump() if doc["id"] == key]


class OnlineHandler(Handler):
    max_body = 4_000_000

    def allowed(self):
        origin = self.headers.get("Origin")
        hosts = {self.headers.get("Host"), self.headers.get("X-Forwarded-Host")}
        return origin is None or urlsplit(origin).netloc in hosts

    def page(self, name):
        body = super().page(name)
        return body.replace(b"<html ", b"<html data-online ", 1) if name == "index.html" else body

    def get(self):
        if urlsplit(self.path).path == "/api/check":
            return self.check()
        if urlsplit(self.path).path.startswith("/api/"):
            raise Problem("Not found.", 404)
        super().get()

    def check(self):
        """Asks the model one fixed question and reports how long it took."""
        shelf, talking = self.app
        bot = shelf.at(VERSION)
        start = time.monotonic()
        with talking:
            waited = time.monotonic() - start
            text = "".join(value for kind, value in bot.stream([{"role": "user", "content": "Tell me a joke"}]))
        self.send({"answer": text, "seconds": round(time.monotonic() - start - waited, 2), "loading": shelf.lazy.seconds,
                   "cpu_seconds_used": round(time.process_time(), 1)})

    def answer(self, app, path, data):
        docs = data.pop("docs", [])
        self.now = OnlineApp(docs if isinstance(docs, list) else [], *app)
        try:
            super().answer(self.now, path, data)
        finally:
            self.now.store.db.close()
            self.now = None

    now = None

    def send(self, value, status=200):
        super().send({"value": value, "docs": self.now.store.dump()} if self.now and status == 200 else value, status)


def main():
    from infinity_bot.small import SmallBot
    newest = Path(os.environ["MODEL_FILE"])
    bot = Shelf(lambda version: SmallBot(newest if version == VERSION else newest.with_name(f"infi-{version}.gguf")), VERSION)
    port = int(os.environ.get("PORT", 80))
    print(f"Listening on {port}", flush=True)
    serve((bot, threading.Lock()), port, "0.0.0.0", OnlineHandler).serve_forever()


if __name__ == "__main__":
    main()
