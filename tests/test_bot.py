"""Fast checks that need no model or network:  python -m unittest discover tests"""
import unittest
from unittest.mock import patch

import requests

from infinity_bot import tools
from infinity_bot.talk import parse_tool_call, trim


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
