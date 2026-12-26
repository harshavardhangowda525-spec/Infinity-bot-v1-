"""Finds things on the internet: Wikipedia, today's news, and the whole web if there is a search key.

Only services that allow it are used. A Tavily key in SEARCH_KEY (tavily.com, free for 1,000 searches a month)
adds the rest of the web. Everything here returns {"title", "text", "source"} or None and never raises.
"""
import html
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import requests

from .library import ENDS, SMALL, Library, plain, stem

HEADERS = {"User-Agent": "InfinityAssistant/3.0"}
TIMEOUT = 4
FEEDS = {
    "world": ["https://feeds.bbci.co.uk/news/world/rss.xml", "https://www.theguardian.com/world/rss"],
    "india": ["https://www.thehindu.com/news/national/feeder/default.rss", "https://indianexpress.com/feed/"],
    "bangalore": ["https://www.thehindu.com/news/cities/bangalore/feeder/default.rss"],
    "business": ["https://www.thehindu.com/business/feeder/default.rss", "https://feeds.bbci.co.uk/news/business/rss.xml"],
    "sport": ["https://www.thehindu.com/sport/feeder/default.rss", "https://feeds.bbci.co.uk/sport/rss.xml"],
    "technology": ["https://feeds.bbci.co.uk/news/technology/rss.xml", "https://www.theguardian.com/technology/rss"],
}
TOPICS = {"india": "india indian national", "bangalore": "bangalore bengaluru karnataka", "business": "business economy finance",
          "sport": "sport sports", "technology": "technology tech", "world": "world international global"}
INSIDE = {"cricket": "sport", "football": "sport", "tennis": "sport", "ipl": "sport", "stock": "business", "market": "business", "ai": "technology"}  # read that part of the paper, and look for the word too
NEWS = re.compile(r"\b(news|headlines?)\b", re.I)
NOT_NEWS = re.compile(r"\b(good news|bad news|fake news|news ?paper|newsletter|write|website|what is (the )?news|who invented)\b", re.I)
SEARCH = re.compile(r"^\W*(?:(?:hey|hi|ok|okay|infi|please|pls|can you|could you|go|and|now)\b[\s,]*)*(?:search|google|browse|look up)\b(?:\s+(?:up|on|in|the|web|internet|online|net|google|it|for)\b)*\s*(?:and (?:tell|find)(?: me)?\s*)?(.{2,})", re.I | re.S)
ASKED = re.compile(r"\b(?:on|from|in|using|through|over) (?:the )?(?:internet|web|google|net|wikipedia)\b|\bonline\b", re.I)
NOW = re.compile(r"\b(latest|current|currently|recent|recently|nowadays|these days|as of now|right now|this year|20(?:2[3-9]|[3-9]\d))\b|"
                 r"\bwho(?: is|'s| are)\b.*\b(president|prime minister|chief minister|cm|pm|ceo|captain|governor|king|queen|chairman|minister|coach|mayor|champions?)\b|\bwho won\b", re.I)
NOT_WEB = re.compile(r"\b(weather|temperature|time|date|day|my|your|you|me|i|we)\b", re.I)
SAME = {"tall": "height", "high": "height", "long": "length", "big": "area", "old": "born", "won": "defeated winning awarded", "win": "defeated winning awarded", "winner": "defeated winning awarded", "cost": "price", "ceo": "ceo chief executive", "cm": "chief minister", "pm": "prime minister", "released": "release", "invented": "invention inventor invented", "people": "population", "richest": "wealthiest richest"}  # how a page says what people ask
ROLES = set("current currently latest recent now president prime minister chief cm pm ceo captain governor king queen chairman coach mayor champion champions won win tall high old big population capital".split())
SOUNDS = re.compile(r"\s*\((?=[^()]*(?:[ˈːəɪʊʌɑɒɔɛæŋʃʒθð]|pronunciation|[A-Z]{2,}-))[^()]*(?:\([^()]*\)[^()]*)*\)")  # how a name is said
FACT = re.compile(r"^(?:(?:hey|hi|ok|infi|please|and|so)\b[\s,]*)*(?:(?:which|who|whose|when|where) .{6,}|what(?:'s| is| was| are| were| does| do| did| colou?r| kind| type| animal| country| city| year) .{4,}|how (?:tall|high|long|big|old|far|deep|many|heavy|fast|large) .{6,}|.{0,3}tell me about .{3,})", re.I)
SUMS = re.compile(r"\d\s*[-+*/x×÷%^]|\b(times|plus|minus|divided|percent|squared?|convert|average|interest|fahrenheit|celsius|sum|total|bill|km|miles|kg|pounds)\b|\b(yesterday|last night|last weekend|this|that|it|its|he|she|his|her|they|their|there|those|these|clock|matter|trading|infi|infinity|website)\b", re.I)
PAUSE = 1.5  # seconds before a busy page is tried again
KEEP = 900  # characters the model gets to read


def wants(text):
    """What a message needs from the internet: ("news", words), ("web", words) or None. Plain rules, no model."""
    text = " ".join(text.split())
    if len(text) > 300:
        return None
    if NEWS.search(text) and not NOT_NEWS.search(text):
        return "news", text
    asked = SEARCH.match(text)
    if asked and not re.match(r"(at|after|like|good|forward)\b", asked[1], re.I):
        return "web", ASKED.sub("", asked[1]).strip(" ?.!")
    if ASKED.search(text) and (len(ASKED.sub("", text).split()) < 7 or re.search(r"\b(find|check|tell|get|what|who|when|where|how|which)\b", text, re.I)) and not re.search(r"\b(sell|selling|store|shop|website|site|put|my)\b", text, re.I):
        return "web", ASKED.sub("", text).strip(" ?.!")
    if NOW.search(text) and not NOT_WEB.search(text) and len(text.split()) > 2:
        return "web", text.strip(" ?.!")
    if FACT.match(text) and not SUMS.search(text) and not NOT_WEB.search(text):  # better read than guessed from memory
        return "fact", text.strip(" ?.!")
    return None


_rest = {}  # service -> when it may be asked again


def _get(url, params=None):
    service = "/".join(url.split("/")[2:4])
    if time.time() < _rest.get(service, 0):
        raise requests.ConnectionError(f"{service} asked us to wait")
    answer = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    if answer.status_code == 429:
        wait = answer.headers.get("Retry-After", "")
        _rest[service] = time.time() + (min(int(wait), 3600) if wait.isdigit() else 30)
    answer.raise_for_status()
    return answer


def bare(page):
    """The words of a piece of HTML."""
    page = re.sub(r"(?s)\{\{.*?\}\}", " ", page)  # notes for editors
    page = re.sub(r"(?s)<(script|style|sup|math|figure)\b.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).replace(" ,", ",").replace(" .", ".").replace("( ", "(").replace(" )", ")").strip()


# ---- Wikipedia
def _asked(query):
    """Words that can name an article themselves. Wikipedia sends short names on, so "2026 IPL" works."""
    exact = re.sub(r"^(?:(?:who|what|whats|whos|is|are|was|were|s|the|a|an|current|currently|latest|tell|me|about|won|win|wins)\s+)+", "", plain(query))
    thing = " ".join(w for w in exact.split() if w not in SMALL | ROLES)
    dated = re.sub(r"^(.+) (20\d\d)$", r"\2 \1", thing)  # "ipl 2026" is filed under "2026 IPL"
    # "tesla cybertruck" is filed under "Tesla Cybertruck", "quantum computing" under "Quantum computing": titles follow capitals.
    names = [exact, " ".join(w if w in SMALL else w.capitalize() for w in exact.split())]
    names += [dated.upper() if len(thing.split()[0]) < 5 else " ".join(w.capitalize() for w in dated.split())] if dated else []
    return list(dict.fromkeys(n for n in names if n))


def _names(query, asked):
    """Articles that exist under the names asked for, and what Wikipedia's search finds. One request does both."""
    got = _get("https://en.wikipedia.org/w/api.php", {"action": "query", "list": "search", "srsearch": query, "srlimit": 4, "titles": "|".join(asked), "redirects": 1, "format": "json"}).json()["query"]
    real = {p["title"] for p in got.get("pages", {}).values() if "missing" not in p and "invalid" not in p}
    sent = {r["from"]: r["to"] for step in ("normalized", "redirects") for r in got.get(step, [])}
    found = []
    for name in asked:
        title = sent.get(name, name)
        title = sent.get(title, title)
        found += [(name, title)] if title in real else []
    return found + [(r["title"], r["title"]) for r in got.get("search", [])]


def _article(title):
    """(title, facts from the box beside the article, its paragraphs, address)"""
    url = "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"))
    page = _get(url).text
    title = re.sub(r" - Wikipedia$", "", bare((re.search(r"<title>(.*?)</title>", page) or ["", title])[1]))  # after being sent on
    body = page[page.find('id="mw-content-text"'):]
    box = re.search(r'(?s)<table class="infobox.*?</table>', body)
    facts = []
    for name, value in re.findall(r"(?s)<tr[^>]*>\s*<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>", box[0]) if box else []:
        name, value = bare(name).strip("• "), bare(value)
        if 0 < len(name) < 40 and 0 < len(value) < 160:
            facts.append(f"{name}: {value}.")
    holder = re.search(r"(?s)>\s*Incumbent(?:</?\w[^>]*>|\s|&#160;)*(.{0,900}?)(?:since|</td>)", box[0]) if box else None
    if holder and 3 < len(bare(holder[1])) < 80:
        facts.insert(0, f"The current {title} is {bare(holder[1])}.")
    parts = [bare(p) for p in re.findall(r"(?s)<p\b[^>]*>(.*?)</p>", body)[:60]]
    return title, facts, [p for p in parts if len(p) > 40], url


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[a-z0-9)\"%][.!?])\s+(?=[A-Z\"])", text) if s.strip()]


def choose(query, title, facts, parts):
    """The opening sentence, then what shares most words with the question."""
    about = {stem(w) for asked in plain(query).split() for w in [asked, *SAME.get(asked, "").split()] if w not in SMALL} - {stem(w) for w in plain(title).split()}
    parts = [SOUNDS.sub("", parts[0], count=1), *parts[1:]] if parts else []
    lines = [s for p in parts for s in sentences(p) if len(s) > 25]
    if not lines:
        return ""
    if set(plain(query).split()) & ROLES:
        extra_first = [f for f in facts if f.startswith("The current ")]
        lines[1:1] = extra_first
        facts = [f for f in facts if f not in extra_first]
    share = lambda s: 9 if s.startswith("The current ") else len(about & {stem(w) for w in plain(s).split()})
    chosen, room = {0}, KEEP - len(lines[0])
    extra = []
    for fact in sorted(facts, key=lambda f: -share(f))[:3]:
        if share(fact) and len(fact) < room:
            extra.append(fact)
            room -= len(fact) + 1
    for i in sorted(range(1, len(lines)), key=lambda i: (-share(lines[i]), i)):
        if len(lines[i]) < room and len(chosen) < 6:
            chosen.add(i)
            room -= len(lines[i]) + 1
    rest = sorted(chosen - {0})
    if about or any(l.startswith("The current ") for l in lines[1:2]):  # what answers the question goes first: a small model reads the start best
        top = max(rest, key=lambda i: (share(lines[i]), -i), default=0)
        if not extra and top and share(lines[top]) > share(lines[0]):
            rest.remove(top)
            extra = [lines[top]]
        better = [e for e in extra if share(e) > share(lines[0])]
        return " ".join([*better, lines[0], *(e for e in extra if e not in better), *(lines[i] for i in rest)])[:KEEP + 300]
    return " ".join([lines[0], *(lines[i] for i in rest)])[:KEEP + 300]


def wikipedia(query):
    query = re.sub(r"\b(right now|at the moment|as of now|nowadays|these days|today|now|please|currently)\b", " ", query, flags=re.I).strip()
    words = {stem(w) for w in plain(query).split() if w not in SMALL}
    if not words:
        return None

    def fit(names):
        """The best article is named after what was asked, and after little else."""
        return max(3 * len(words & n) - .9 * len(n - words) - (0 if words & n else 3) for n in ({stem(w) for w in plain(name).split()} for name in names))
    asked = _asked(query)
    try:
        names = _names(query, asked)
    except (requests.RequestException, KeyError, ValueError):  # busy: try the likeliest names
        near = Library().find(query)
        names = [(n, n) for n in asked[1:2] + asked[-1:] + ([near["title"]] if near else [])]
    names = list({title: (name, title) for name, title in sorted(names, key=fit)}.values())[::-1]  # each once, best first
    best, read, missed = None, 0, None
    for name, title in names[:3]:
        if missed is not None and fit((name, title)) < missed - 1:
            break  # the right page couldn't be opened: one that only looks like it would give a wrong answer
        try:
            try:
                title, facts, parts, url = _article(title)
            except requests.RequestException as problem:  # busy: once more after a moment
                if getattr(problem.response, "status_code", 0) == 404:
                    raise ValueError("no such page") from None
                wait = max(_rest.values(), default=0) - time.time()
                if wait > 4:  # it asked for a longer rest: respect that
                    raise
                time.sleep(max(wait, PAUSE))
                title, facts, parts, url = _article(title)
        except ValueError:
            continue
        except requests.RequestException:
            missed = fit((name, title)) if missed is None else missed
            continue
        text = choose(query, title, facts, parts)
        if set(re.findall(r"\b20\d\d\b", query)) - set(re.findall(r"20\d\d", title + text)):
            continue  # it is about another year
        value = fit((name, title)) + len(words & {stem(w) for w in plain(text).split()})
        if text and value > 0 and (best is None or value > best[0]):
            best = value, {"title": title, "text": text, "source": url}
        read += 1
        if read == 2 or value >= 4 * len(words):  # it covers everything that was asked
            break
    return best[1] if best else None


# ---- the whole web, with a key
def everywhere(query):
    key = os.environ.get("SEARCH_KEY")
    if not key:
        return None
    answer = requests.post("https://api.tavily.com/search", json={"query": query, "max_results": 4, "include_answer": False}, headers={"Authorization": f"Bearer {key}"}, timeout=10)
    answer.raise_for_status()
    found = answer.json().get("results") or []
    if not found:
        return None
    text = choose(query, "", [], [bare(r.get("content") or "") for r in found])
    return {"title": found[0]["title"], "text": text, "source": found[0]["url"]} if text else None


_known = {}


def search(query):
    """The best thing the internet says about some words. Remembered for ten minutes."""
    key = plain(query)
    when, found = _known.get(key, (0, None))
    if time.time() - when < 600:
        return found
    for look in (everywhere, wikipedia):
        try:
            found = look(query)
        except (requests.RequestException, KeyError, ValueError, TypeError):
            continue
        if found:
            if len(_known) > 200:
                _known.clear()
            _known[key] = time.time(), found
            return found
    return None


# ---- the news
_kept = {}


def _feed(url):
    when, items = _kept.get(url, (0, []))
    if time.time() - when < 600:
        return items
    items = []
    for item in re.findall(r"(?s)<item\b.*?</item>", _get(url).text)[:40]:
        part = lambda tag: html.unescape(re.sub(r"(?s)<!\[CDATA\[(.*?)\]\]>", r"\1", (re.search(rf"(?s)<{tag}\b[^>]*>(.*?)</{tag}>", item) or ["", ""])[1])).strip()
        try:
            at = parsedate_to_datetime(part("pubDate")).timestamp()
        except (ValueError, TypeError):
            at = 0
        if part("title") and part("link").startswith("https://"):
            items.append({"title": bare(part("title")), "about": bare(part("description"))[:300], "url": part("link"), "at": at})
    _kept[url] = time.time(), items
    return items


def news(words):
    """The newest headlines, about something if it was named: {"topic", "items"}."""
    said = set(plain(words).split())
    topics = [t for t, names in TOPICS.items() if said & set(names.split())]
    wanted = topics + [t for w, t in INSIDE.items() if w in said or w + "s" in said]
    ignore = SMALL | {w for t in topics for w in TOPICS[t].split()} | set("news headline headlines today todays latest top breaking new show recent happening s now current currently update updates whats going search internet web online google".split())
    about = {stem(w) for w in said - ignore}
    urls = [u for t in (dict.fromkeys(wanted) if wanted else FEEDS) for u in FEEDS[t]] if wanted or about else FEEDS["india"][:1] + FEEDS["world"][:1]
    with ThreadPoolExecutor(6) as pool:
        def safe(url):
            try:
                return _feed(url)
            except requests.RequestException:
                return []
        lists = list(pool.map(safe, urls))
    if about:
        rank = lambda i: len(about & {stem(w) for w in plain(i["title"] + " " + i["about"]).split()})
        items = sorted((i for some in lists for i in some if rank(i) >= max(1, len(about) - 1)), key=lambda i: (-rank(i), -i["at"]))
    else:
        items = [i for row in zip(*[some[:6] for some in lists if some]) for i in row]  # one of each paper in turn
    seen, out = set(), []
    for i in items:
        if plain(i["title"]) not in seen:
            seen.add(plain(i["title"]))
            out.append({"title": i["title"], "url": i["url"]})
    return {"topic": " ".join(w for w in words.split() if stem(plain(w)) in about), "items": out[:5]}
