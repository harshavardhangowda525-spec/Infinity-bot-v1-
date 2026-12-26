"""Tools the model can call: the clock, the weather, the library and a calculator."""
import ast
import operator
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo, available_timezones

import requests

from . import web
from .library import Library, plain

TIMEOUT = 10
# WMO weather codes, as returned by Open-Meteo.
WMO = {
    0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast", 45: "foggy", 48: "foggy",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 56: "freezing drizzle", 57: "freezing drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain", 67: "freezing rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains", 80: "light showers", 81: "showers",
    82: "heavy showers", 85: "snow showers", 86: "heavy snow showers", 95: "thunderstorms",
    96: "thunderstorms with hail", 99: "thunderstorms with hail",
}


class CityNotFound(Exception):
    pass


def _get_json(url, params=None):
    response = requests.get(url, params=params, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()


def _geocode(city):
    data = _get_json("https://geocoding-api.open-meteo.com/v1/search", {"name": city, "count": 1})
    if not data.get("results"):
        raise CityNotFound(city)
    return data["results"][0]


def _format_time(now, city=None):
    result = {"city": city} if city else {}
    result["time"] = now.strftime("%I:%M %p").lstrip("0")
    result["date"] = f"{now:%A}, {now.day} {now:%B %Y}"
    return result


def get_time(city=None, zone=None):
    if not city:
        return _format_time(datetime.now(ZoneInfo(zone) if zone in available_timezones() else None))
    # Many big cities are time zone names already, so no network is needed.
    wanted = city.strip().lower().replace(" ", "_")
    for zone in available_timezones():
        if "/" in zone and not zone.startswith("Etc/") and zone.rsplit("/", 1)[-1].lower() == wanted:
            return _format_time(datetime.now(ZoneInfo(zone)), city)
    place = _geocode(city)
    return _format_time(datetime.now(ZoneInfo(place["timezone"])), place["name"])


def _open_meteo(city):
    place = _geocode(city)
    now = _get_json("https://api.open-meteo.com/v1/forecast", {
        "latitude": place["latitude"], "longitude": place["longitude"],
        "current": "temperature_2m,weather_code"})["current"]
    return {"city": place["name"], "temperature_c": round(now["temperature_2m"]),
            "condition": WMO.get(now["weather_code"], "unknown")}


def _wttr(city):
    now = _get_json(f"https://wttr.in/{quote(city, safe='')}", {"format": "j1"})["current_condition"][0]
    return {"city": city, "temperature_c": int(now["temp_C"]),
            "condition": now["weatherDesc"][0]["value"].strip().lower()}


def get_weather(city=None):
    if not city:
        return {"error": "no city given"}
    try:
        return _open_meteo(city)
    except (requests.RequestException, KeyError, ValueError):
        return _wttr(city)  # backup when Open-Meteo is down or rate limited


SIGNS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
         ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos}


def work_out(expression):
    """Plain arithmetic only. The text never runs as code."""
    def value(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in SIGNS:
            return SIGNS[type(node.op)](value(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in SIGNS:
            left, right = value(node.left), value(node.right)
            if isinstance(node.op, ast.Pow) and (abs(right) > 64 or abs(left) > 1e6):
                raise ValueError("too big")
            return SIGNS[type(node.op)](left, right)
        raise ValueError("not a sum")
    text = expression.replace("×", "*").replace("÷", "/").replace("^", "**").replace(",", "").strip()
    if len(text) > 200:
        raise ValueError("too long")
    result = value(ast.parse(text, mode="eval").body)
    if isinstance(result, complex) or abs(result) > 1e18:
        raise ValueError("too big")
    result = round(result, 6 if abs(result) < 1 else 2)
    return int(result) if result == int(result) else result


LIBRARY = Library()


def named(found, query):
    """Is the article about something the question names? If not, it may only look alike."""
    if not found:
        return False
    asked = plain(query).split()
    return all(any(w == a or len(w) > 5 and w[:6] == a[:6] for a in asked) for w in plain(found["title"]).split())


def look_up(query, live=False):
    """The library knows everyday things. The internet knows the rest, and what is new."""
    near = LIBRARY.find(query)
    if live and not named(near, query):
        near = web.search(query) or near
    return near or {"error": "nothing found"}


def run_tool(name, arguments, zone=None, live=False):
    """Run a tool call from the model. Always returns a dict, never raises.

    zone is the user's own time zone, used when they ask for the time without a city.
    """
    arguments = arguments if isinstance(arguments, dict) else {}
    try:
        if name == "calculate":
            return {"result": work_out(str(arguments.get("expression") or ""))}
        if name == "look_up":
            return look_up(str(arguments.get("query") or "")[:200], live)
        if name not in ("get_time", "get_weather"):
            return {"error": "unknown tool"}
        city = arguments.get("city") or None
        if city is not None and not isinstance(city, str):
            return {"error": "city not found"}
        return get_time(city, zone) if name == "get_time" else get_weather(city)
    except CityNotFound:
        return {"error": "city not found"}
    except (ArithmeticError, SyntaxError, RecursionError, MemoryError):
        return {"error": "can't work that out"}
    except (requests.RequestException, KeyError, ValueError, IndexError, TypeError):
        return {"error": "can't work that out" if name == "calculate" else "service unavailable"}
