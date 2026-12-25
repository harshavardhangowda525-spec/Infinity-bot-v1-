"""Fast checks that need no model or network:  python -m unittest discover tests"""
import unittest
from unittest.mock import patch

import requests

from infinity_app import repair
from infinity_app.online import LazyBot
from infinity_bot import plan, tools
from infinity_bot.config import render
from infinity_bot.talk import LIVE_OFF, Talker, parse_tool_call, trim


class ToolTests(unittest.TestCase):
    def test_local_and_city_time(self):
        self.assertEqual(set(tools.run_tool("get_time", {})), {"time", "date"})
        with patch.object(tools, "_get_json", side_effect=AssertionError("no network needed")):
            self.assertEqual(tools.run_tool("get_time", {"city": "Tokyo"})["city"], "Tokyo")

    def test_weather_uses_backup(self):
        def fake(url, params=None):
            if "wttr" in url:
                return {"current_condition": [{"temp_C": "9", "weatherDesc": [{"value": "Cloudy "}]}]}
            raise requests.HTTPError("429")
        with patch.object(tools, "_get_json", fake):
            self.assertEqual(tools.run_tool("get_weather", {"city": "Paris"}),
                             {"city": "Paris", "temperature_c": 9, "condition": "cloudy"})

    def test_errors_never_raise(self):
        with patch.object(tools, "_get_json", return_value={}):
            self.assertEqual(tools.run_tool("get_weather", {"city": "Blorp"}), {"error": "city not found"})
        with patch.object(tools, "_get_json", side_effect=requests.ConnectionError):
            self.assertEqual(tools.run_tool("get_weather", {"city": "Paris"}), {"error": "service unavailable"})
        self.assertIn("error", tools.run_tool("nope", {}))
        self.assertIn("error", tools.run_tool("get_weather", {"city": 5}))


    def test_sums(self):
        for text, answer in {"12.5*4": 50, "2400*0.15": 360, "18**2": 324, "(5+3)/4": 2}.items():
            self.assertEqual(tools.run_tool("calculate", {"expression": text}), {"result": answer})
        for text in ("1/0", "__import__('os')", "9**9**9", ""):
            self.assertIn("error", tools.run_tool("calculate", {"expression": text}))


class Scripted(Talker):
    """Says the given lines, one after another."""

    def __init__(self, *lines):
        self.lines, self.read = list(lines), []

    def _pieces(self, messages, context, sample, stop, max_new_tokens=400, code=False):
        self.read.append(render(messages, context, code))
        text = self.lines.pop(0)
        yield from (text[i:i + 7] for i in range(0, len(text), 7))


PLAN = "name: Loha\nkind: gym\nplace: Pune\nscene: tunnel\nlook: dark cinematic orange\nheadline: Every plate counts\nline: A gym.\n" \
       "offer: Strength: Lift.\noffer: Rowing: Pull.\nstep: One: Come.\nclose: Come and lift\nbutton: Book\npages: Home, Training, Contact"


class PlanTests(unittest.TestCase):
    def test_plan_is_streamed_and_completed(self):
        events = list(Scripted("name: Loha\nrubbish\nlook: dark <b> orange\nscene: nowhere\n").plan("A gym"))
        self.assertEqual(events[0], ("line", ("name", "Loha")))
        done = dict(plan.read(events[-1][1]))
        self.assertEqual((done["look"], done["scene"], done["pages"]), ("dark cinematic orange", "type", "Home, Services, About, Contact"))

    def test_change_only_touches_what_was_asked(self):
        kind, text = list(Scripted("look: dark cinematic blue").plan("A gym", PLAN, "make it blue"))[-1]
        self.assertEqual((kind, text), ("plan", PLAN.replace("orange", "blue")))
        self.assertEqual(list(Scripted("say: Not yet.").plan("A gym", PLAN, "add payments"))[-1], ("say", "Not yet."))

    def test_changing_a_homepage_adds_no_pages(self):
        page = PLAN.replace("Home, Training, Contact", "Home")
        self.assertEqual(list(Scripted("look: dark cinematic blue").plan("A gym", page, "make it blue"))[-1][1], page.replace("orange", "blue"))
        done = list(Scripted("pages: Home, Training").plan("A gym", page, "build the whole website"))[-1][1]
        self.assertTrue(done.endswith("pages: Home, Training"))

    def test_online_bot_passes_plans_on(self):
        bot = LazyBot(lambda: Scripted("name: Loha"))
        self.assertEqual(next(bot.plan("A gym")), ("line", ("name", "Loha")))

    def test_library_works_with_live_data_off(self):
        ask = '<tool_call>\n{"name": "%s", "arguments": %s}\n</tool_call>'
        bot = Scripted(ask % ("calculate", '{"expression": "2+2"}'), "It's 4.")
        self.assertEqual("".join(v for k, v in bot.stream([{"role": "user", "content": "2+2"}], live=False) if k == "text"), "It's 4.")
        bot = Scripted(ask % ("get_weather", '{"city": "Pune"}'))
        self.assertEqual(list(bot.stream([{"role": "user", "content": "weather"}], live=False)), [("text", LIVE_OFF)])


class RepairTests(unittest.TestCase):
    def test_common_faults_are_fixed(self):
        page = '<html><head></head><body><div><img src="img/Hero-shot.JPG"><a href="abuot.html">x</a></body></html>'
        faults, text = repair.look("index.html", page, {"index.html": b"", "img/hero-shot.jpg": None})
        self.assertIn('<img alt="Hero shot" src="img/hero-shot.jpg">', text)
        self.assertIn("width=device-width", text)
        self.assertEqual({f["title"] for f in faults if not f["fixed"]}, {"<div> is never closed", "A link leads nowhere"})
        self.assertEqual(repair.look("index.html", text, {"index.html": b"", "img/hero-shot.jpg": None})[1], text)

    def test_big_screen_styles_are_left_alone(self):
        css = "@media (min-width: 800px) { .a { width: 700px } } .b { width: 900px; max-width: 100% } .c { width: 640px }"
        self.assertEqual(repair.look("a.css", css, {})[1], css.replace("width: 640px", "width: min(100%, 640px)"))


class ParseTests(unittest.TestCase):
    def test_tool_calls(self):
        self.assertIsNone(parse_tool_call("Hello!"))
        self.assertEqual(parse_tool_call('<tool_call>\n{"name": "get_time", "arguments": {}}\n</tool_call>'), ("get_time", {}))
        self.assertEqual(parse_tool_call("<tool_call>oops</tool_call>"), ("invalid", {}))

    def test_trim_starts_at_user(self):
        messages = [{"role": r, "content": ""} for r in ["user", "assistant", "tool", "assistant"] * 5]
        self.assertEqual(trim(messages)[0]["role"], "user")


if __name__ == "__main__":
    unittest.main()
