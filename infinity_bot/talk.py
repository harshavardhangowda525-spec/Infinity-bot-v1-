"""The reply loop: think, maybe call a tool, answer. Works with any engine that runs the model."""
import json
import re
import threading
import time

from data.drawings import ART, MOVES

from . import names, plan, web
from .edits import MOVING, apply, back_on_track, finish, finish_main, movement, one_by_one, only_add, readable, true_colour
from .tools import named, run_tool

TOOL_TAG = "<tool_call>"
TOOL_CALL = re.compile(r"<tool_call>\s*(.*?)\s*(?:</tool_call>|$)", re.S)
MAX_TOOL_ROUNDS = 2
MAX_HISTORY = 12  # messages kept, so long chats stay fast
LOST = "Sorry, I couldn't work that out. Could you ask me another way?"
OPENING = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>"""  # the same for every website
LIVE = {"get_time", "get_weather"}
LIVE_OFF = "The internet is off, so I can't check that. You can turn it on below the message box."


def parse_tool_call(text):
    """Return (name, arguments) if the model asked for a tool, else None."""
    match = TOOL_CALL.search(text)
    if not match:
        return None
    try:
        call = json.loads(match.group(1))
        arguments = call.get("arguments") or {}
        return str(call["name"]), arguments if isinstance(arguments, dict) else {}
    except (json.JSONDecodeError, KeyError, AttributeError):
        return "invalid", {}


def for_reading(result):
    """What the model reads of a result: not where it came from, which the page shows."""
    return {k: v for k, v in result.items() if k != "source"}


def tool_call_message(name, arguments):
    return {"role": "assistant", "content": "", "tool_calls": [
        {"type": "function", "function": {"name": name, "arguments": arguments}}]}


def trim(messages):
    """Keep recent messages, always starting at a user turn."""
    recent = messages[-MAX_HISTORY:]
    while recent and recent[0]["role"] != "user":
        recent = recent[1:]
    return recent


class Talker:
    """An engine adds `_pieces`, which writes one assistant message bit by bit."""

    def _pieces(self, messages, context, sample, stop, max_new_tokens=400, code=False, begun=""):
        raise NotImplementedError

    def stream(self, messages, context="", zone=None, live=True, sample=False, stop=None):
        """Answer the last user message. Yields ("step", {...}) for tools and ("text", piece) for words."""
        stop = stop or threading.Event()
        messages = list(messages)
        about_name = names.reply(messages, context) if messages else None
        if about_name:
            yield "text", about_name
            return
        need = web.wants(messages[-1]["content"]) if live and messages else None
        if need and need[0] == "news":
            found = web.news(need[1])
            if found["items"]:
                yield "step", {"name": "news", "arguments": {"query": need[1]}, "result": found}
                about = f" about {found['topic']}" if found["topic"] else ""
                yield "text", f"Here are the latest headlines{about}:\n" + "\n".join(f"{i}. {item['title']}" for i, item in enumerate(found["items"], 1))
                return
            need = ("web", found["topic"]) if found["topic"] else None
        if need:
            result = run_tool("look_up", {"query": need[1]}, live=True) if need[0] == "fact" else web.search(need[1])
            if not result:  # the library is older: fine for facts, wrong for what is new
                result = {"error": "nothing found"} if web.NOW.search(need[1]) or web.NOW.search(messages[-1]["content"]) else run_tool("look_up", {"query": need[1]})
            if need[0] == "fact" and not named(result if "title" in result else None, need[1]):
                need = None  # answer as usual
        if need:
            yield "step", {"name": "look_up", "arguments": {"query": need[1]}, "result": result}
            if "error" in result:
                yield "text", "I searched, but I couldn't find anything about that. Could you ask it another way?"
                return
            messages += [tool_call_message("look_up", {"query": need[1]}), {"role": "tool", "content": json.dumps(for_reading(result), ensure_ascii=False)}]
        for turn in range(MAX_TOOL_ROUNDS + 1):
            text, shown = "", 0
            for piece in self._pieces(trim(messages), context, sample, stop):
                text += piece
                start = text.lstrip()
                if start.startswith(TOOL_TAG) or TOOL_TAG.startswith(start):
                    continue  # a tool call, or too early to tell
                if shown == 0:
                    text = start
                yield "text", text[shown:]
                shown = len(text)
            call = parse_tool_call(text)
            if shown or stop.is_set():
                return
            if not call or turn == MAX_TOOL_ROUNDS:
                yield "text", LOST
                return
            if not live and call[0] in LIVE:
                yield "text", LIVE_OFF
                return
            result = run_tool(*call, zone=zone, live=live)
            yield "step", {"name": call[0], "arguments": call[1], "result": result}
            messages += [tool_call_message(*call), {"role": "tool", "content": json.dumps(for_reading(result), ensure_ascii=False)}]

    def plan(self, brief, current="", change="", whole=True, sample=False):
        """Plan a website, or change one. Yields ("line", (part, words)) as it writes, then ("plan", text) or ("say", text)."""
        messages = [{"role": "user", "content": brief}]
        several = lambda lines: "," in dict(lines).get("pages", "")
        old = plan.read(current)
        old = plan.tidy(old, brief, several(old)) if old else []
        if old:
            messages += [{"role": "assistant", "content": plan.write(old)}, {"role": "user", "content": change}]
        lines, rest = [], ""
        for piece in self._pieces(messages, "", sample, threading.Event(), 420, True):
            *done, rest = (rest + piece).split("\n")
            for line in plan.read("\n".join(done)):
                lines.append(line)
                yield "line", line
        for line in plan.read(rest):
            lines.append(line)
            yield "line", line
        said = next((words for part, words in lines if part == "say"), None)
        new = plan.merge(old, [line for line in lines if line[0] != "say"]) if old else lines
        if old and (said or new == old):
            yield "say", said or "I couldn't tell what to change. Try naming the part, like the headline, the colour or a page."
        else:
            yield "plan", plan.write(plan.tidy(new, brief, several(new) if old else whole))

    def _homepage(self, messages, sample, stop, text):
        """The homepage as it is written. In the styles, each line is read before it is shown: a colour or movement that
        doesn't suit what Infi itself said is put right, and Infi carries on from there."""
        moves = None
        while True:
            line, again = "", False
            pieces = self._pieces(messages, "", sample, stop, 2400, True, text)
            for piece in pieces:
                if not piece or "</style>" in text:
                    end = (text + piece).rfind("</svg>") + 6
                    if end > max(len(text), 6) and (text + piece)[end:end + 1] != "\n":  # a drawing ends with its line; what follows it here is stray
                        piece = (text + piece)[len(text):end] + "\n"
                        again = True
                    text += piece
                    yield piece
                    if again:
                        break
                    continue
                put = back_on_track(line + piece, text)
                if put:
                    line, again, piece = "", True, put
                    text += piece
                    yield piece
                    break
                *rows, line = (line + piece).split("\n")
                for row in rows:
                    right = readable(true_colour(row, text), text)
                    if right == row and moves is None and MOVING.match(row):
                        moves = self._moves(messages, stop, text)
                        again = True  # reading the name moved the model on: go back to this line
                    fixed = movement(row, text, moves) if moves is not None else None
                    right = right if fixed is None else fixed
                    new = right + "\n" if right or not row else ""
                    text += new
                    yield new
                    again = again or right != row
                    if again:
                        break
                if again:
                    break
            pieces.close()
            if stop.is_set() or not again:
                yield line
                return

    def _moves(self, messages, stop, text):
        """How the drawing should move: Infi names the business, as it does on the drawing, and each kind has its movement."""
        name, pieces = "", self._pieces(messages, "", False, stop, 2400, True, text + '</style>\n</head>\n<body>\n<main>\n<svg role="img" aria-label="')
        for piece in pieces:
            name += piece
            if '"' in name or len(name) > 40:
                break
        pieces.close()
        drawing = "\n".join(ART.get(name.split('"')[0], []))
        return [(move, *MOVES[move]) for move in MOVES if f'class="{move}"' in drawing] if drawing else None

    def write(self, brief, code="", page="", change="", sample=False, stop=None, begun="", until=None):
        """Write a homepage, another page of it, or a change to it, as code.

        Yields ("text", piece) while writing, then ("code", finished) or ("say", words) if it didn't work out.
        `until` is the time to stop for now, with ("more", ""): the next call carries on from `begun`, the text so far."""
        messages, stop = [{"role": "user", "content": brief}], stop or threading.Event()
        if code:
            messages += [{"role": "assistant", "content": code}, {"role": "user", "content": f"Write the {page} page."}]
        if code and not page:
            yield from self._changes(brief, code, change, sample, stop, begun, until)
            return
        if not begun:  # a page always starts like this; without it Infi may start with notes
            begun = "<main>\n<style>\n" if code else OPENING
            yield "text", begun
        text = begun
        for piece in self._homepage(messages, sample, stop, begun) if not code else self._pieces(messages, "", sample, stop, 700, True, begun):
            text += piece
            yield "text", piece
            if piece and until and time.monotonic() > until:
                yield "more", ""
                return
        done = finish_main(text) if page else finish(text)
        yield ("code", done) if done else ("say", "I lost my way in that code. Please try again.")

    def _changes(self, brief, code, change, sample, stop, begun, until):
        """Makes the changes in a message one at a time. An empty row in the text so far ends each one."""
        written, now, missed, asks = begun.split("\n\n"), code, [], one_by_one(change)
        for ask in asks:
            for page in (code, None):  # first with the page as it was, which is already read; if that no longer fits, with the page as it is now
                page = page or now
                if len(written) > 1:
                    text = written.pop(0)
                else:
                    text = written[0]
                    said = [{"role": "user", "content": brief}, {"role": "assistant", "content": page}, {"role": "user", "content": ask}]
                    for piece in self._pieces(said, "", sample, stop, 700, True, text):
                        text += piece
                        yield "text", piece
                        if piece and until and time.monotonic() > until:
                            yield "more", ""
                            return
                    if stop.is_set():
                        return
                    if len(asks) > 1:
                        yield "text", "\n\n"
                    written = [""]
                new = apply(now, only_add(ask, text.strip()))
                fits = new is not None and new != now and finish(new) == new
                if fits or page == now:
                    break
            if fits:
                now = new
            else:
                missed.append(ask)
        if now == code:
            yield "say", "I couldn't tell what to change. Try naming the part, like the headline, the colour or the button."
            return
        if missed:
            yield "missed", "\n".join(missed)
        yield "code", now

    def reply(self, messages, context=""):
        """Answer the last user message in one go. Adds every new message to `messages`."""
        text = ""
        for kind, value in self.stream(messages, context):
            if kind == "text":
                text += value
            else:
                messages += [tool_call_message(value["name"], value["arguments"]),
                             {"role": "tool", "content": json.dumps(value["result"], ensure_ascii=False)}]
        messages.append({"role": "assistant", "content": text.strip()})
        return text.strip()
