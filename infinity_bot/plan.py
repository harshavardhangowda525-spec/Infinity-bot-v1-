"""A website plan: a few lines of text that Infi writes and the page turns into a real website."""
import re

ORDER = ["name", "kind", "place", "scene", "look", "headline", "line", "offer", "step", "close", "button", "pages"]
MANY = {"offer": 6, "step": 4}
SCENES = ["tunnel", "ribbon", "steam", "shapes", "pearls", "landscape", "blocks", "type", "orbit", "petals"]
COLOURS = ["orange", "red", "pink", "purple", "blue", "sky", "teal", "green", "lime", "yellow", "gold", "cream", "brown", "white"]
FEELINGS = ["cinematic", "editorial", "playful", "calm"]
LINE = re.compile(r"^\s*([a-z]+)\s*:\s*(.+?)\s*$")


def read(text):
    """The model's text as a list of (part, words). Anything that isn't part of a plan is dropped."""
    lines = []
    for row in text.splitlines():
        found = LINE.match(row)
        if found and (found[1] in ORDER or found[1] == "say"):
            lines.append((found[1], found[2][:240]))
    return lines


def write(lines):
    return "\n".join(f"{key}: {value}" for key, value in lines)


def merge(plan, change):
    """The plan with some lines replaced. Offers and steps are replaced as a group."""
    keys = {key for key, _ in change}
    kept = [row for row in plan if row[0] not in keys] + [row for row in change if row[0] in ORDER]
    return sorted(kept, key=lambda row: ORDER.index(row[0]))


def _look(value, brief):
    words = re.findall(r"[a-z]+", value.lower())
    pick = lambda options, default: next((w for w in words if w in options), default)
    return f"{pick(['dark', 'light'], 'dark')} {pick(FEELINGS, 'cinematic')} {pick(COLOURS, 'orange')}"


def tidy(lines, brief="", whole=True):
    """A complete plan, whatever the model left out or got wrong."""
    get = {}
    for key, value in lines:
        get.setdefault(key, []).append(value)
    one = lambda key, default="": get.get(key, [default])[0].strip()
    plan = []
    kind = one("kind", "business").lower()[:40]
    for key in ORDER:
        if key == "scene":
            plan.append((key, one(key) if one(key) in SCENES else "type"))
        elif key == "look":
            plan.append((key, _look(one(key), brief)))
        elif key in MANY:
            seen, rows = set(), []
            for value in get.get(key, []):
                title, _, text = value.partition(":")
                if title.strip().lower() not in seen and text.strip():
                    seen.add(title.strip().lower())
                    rows.append((key, f"{title.strip()[:48]}: {text.strip()}"))
            plan += rows[:MANY[key]]
        elif key == "pages":
            pages = []
            for p in ["Home", *one(key).split(",")]:
                p = p.strip()[:24]
                if p and p.lower() not in [x.lower() for x in pages]:
                    pages.append(p)
            if whole and len(pages) == 1:
                pages += ["Services", "About", "Contact"]
            plan.append((key, ", ".join(pages[:7] if whole else pages[:1])))
        else:
            default = {"name": "none", "kind": "business", "place": "none", "headline": "Good to see you", "line": f"A {kind}.",
                       "close": "Come and say hello", "button": "Get in touch"}[key]
            plan.append((key, one(key) or default))
    return plan
