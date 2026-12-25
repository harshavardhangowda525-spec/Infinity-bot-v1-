"""Lessons for planning websites: a brief becomes a plan, and a request becomes the lines that change."""
import random

from data.trades import COLOURS, HELD_OUT, KINDS
from infinity_bot.plan import merge

FEELINGS = {
    "cinematic": ["cinematic", "bold and dramatic", "dark and bold", "like a film", "intense", "powerful", "moody"],
    "editorial": ["clean and sharp", "minimal", "elegant", "editorial", "modern and simple", "premium", "like a magazine", "classy"],
    "playful": ["playful", "fun and bright", "cheerful", "colourful", "friendly and bouncy", "happy"],
    "calm": ["calm", "soft and quiet", "peaceful", "gentle", "warm and slow", "soothing", "relaxing"]}
PLACES = """Bangalore Mysore Pune Mumbai Delhi Chennai Kochi Goa Jaipur Hyderabad Tumkur London Leeds Bristol Dublin Glasgow Austin Chicago Boston Denver Toronto
Sydney Perth Auckland Dubai Doha Singapore Berlin Hamburg Lisbon Porto Madrid Nairobi Lagos Accra Manila Osaka""".split() + ["New York", "Cape Town", "San Diego", "Salt Lake City", "Koramangala", "Indiranagar"]
FIRST = """Loha Nila Ember Juniper Copper Marigold North Harbour Little Blue Iron Velvet Maple Stone Cedar Lotus Saffron Paper Silver Wild Honest Second Corner Bright Amber Slate
Olive Indigo Banyan Monsoon Tiny Grand Quiet Red Kite Anvil Pearl Mint Cobalt Willow Rustic Urban Royal Shanti Asha Kaveri Tara Veda Mira Arjun Meera Rosa Otto Finn Clara""".split()
SECOND = """House Room Studio Works Lane Collective Club Yard Company Corner & Co Point Lab Place Garden Hall Union Street Story Craft Nest Hub Point & Sons Bros""".split()
ASK = ["{a} for my {k}{n}{p}. {m}", "I need {a} for {n2}, a {k}{p}. {m}", "make {a} for my {k}{n}{p}, {ml}", "build {a} for a {k}{n}{p}. {m}", "{n2} is a {k}{p}. I want {a}. {m}",
       "can you design {a} for my {k}{n}? {pp}{m}", "hey i run a {k}{n}{p} and need {a}. {m}", "{a}, {k}{n}{p}, {ml}", "go ahead with the design of {a} for {n2}, my {k}{p}. {m}", "I want {a} for our {k}{n}{p}. {m}"]
WHOLE = ["a website", "a full website", "a whole website", "a site", "a complete website with all pages", "a modern website"]
HOME = ["a homepage", "just a homepage", "a landing page", "only the homepage", "a one page website"]


def lower(text):
    return text[0].lower() + text[1:]


def a_name(rng):
    roll = rng.random()
    if roll < .3:
        return rng.choice(FIRST)
    if roll < .85:
        return f"{rng.choice(FIRST)} {rng.choice(SECOND)}".replace("& Co", "& Co")
    return f"{rng.choice(FIRST)} {rng.choice(FIRST)}"


def a_plan(rng, kind, name, place, feeling, colour, dark, whole, asked):
    k = KINDS[kind]
    offers = [o for o in k["offers"] if o[0] in asked]
    offers += rng.sample([o for o in k["offers"] if o not in offers], max(0, 3 - len(offers)))
    where = f" in {place}" if place else ""
    names = [lower(o[0]) if not o[0].isupper() else o[0] for o in offers]
    line = rng.choice([f"{'An' if kind[0] in 'aeiou' else 'A'} {kind}{where} for {names[0]}, {names[1]} and {names[2]}.",
                       f"{names[0][0].upper() + names[0][1:]}, {names[1]} and {names[2]}{where}."])
    lines = [("name", name or "none"), ("kind", kind), ("place", place or "none"), ("scene", k["scene"]),
             ("look", f"{'dark' if dark else 'light'} {feeling} {colour}"), ("headline", rng.choice(k["heads"])), ("line", line)]
    lines += [("offer", f"{t}: {s}.") for t, s in offers] + [("step", f"{t}: {s}.") for t, s in k["steps"]]
    pages = ["Home", *k["pages"], "Contact"] if whole else ["Home"]
    return lines + [("close", k["close"]), ("button", k["button"]), ("pages", ", ".join(pages))]


def a_brief(rng, kinds):
    kind = rng.choice(kinds)
    k, whole = KINDS[kind], rng.random() < .65
    name, place = a_name(rng) if rng.random() < .85 else "", rng.choice(PLACES) if rng.random() < .75 else ""
    feeling = rng.choice(list(FEELINGS))
    colour = rng.choice(COLOURS[:-1]) if rng.random() < .55 else ""
    dark = feeling == "cinematic"
    asked = [t for t, _ in rng.sample(k["offers"], rng.choice([0, 2, 3, 3]))]
    said = rng.choice(FEELINGS[feeling])
    if "dark" in said:
        dark = True
    elif rng.random() < .15:
        dark = not dark
        said += ", dark background" if dark else ", light background"
    bits = [rng.choice([f"{said}", f"it should feel {said}", f"make it {said}"])]
    if colour:
        bits.append(rng.choice([f"use {colour}", f"our colour is {colour}", f"{colour} please", f"in {colour}"]))
    if asked:
        low = [lower(t) for t in asked]
        joined = ", ".join(low[:-1]) + " and " + low[-1]
        bits.insert(rng.randint(0, 1), rng.choice([f"we do {joined}", f"we offer {joined}", f"mention {joined}", f"it has {joined}"]))
    a = rng.choice(WHOLE if whole else HOME)
    called = rng.choice([" called {}", " named {}", ", {}", " - {}"]).format(name) if name else ""
    n2 = name or f"my {kind}"
    text = rng.choice(ASK).format(a=a, k=kind, n=called, n2=n2, p=f" in {place}" if place else "", pp=f"It's in {place}. " if place else "",
                                  m=". ".join(b[0].upper() + b[1:] for b in bits) + ".", ml=", ".join(bits))
    if not name:
        text = text.replace(f"{n2}, a {kind}", n2).replace(f"{n2}, my {kind}", n2).replace(f"{n2} is a {kind}", f"I have a {kind}")
    text = text[0].upper() + text[1:] if rng.random() < .6 else text.lower().replace(name.lower(), name) if name and rng.random() < .5 else text
    if rng.random() < .5:  # the page adds the picked feeling and size to the message
        text += f"\nFeeling: {feeling}. Size: {'whole website' if whole else 'homepage'}."
    if not colour:
        natural = {"tunnel": ["orange", "red", "lime"], "steam": ["brown", "orange", "red"], "shapes": ["yellow", "pink", "sky"], "pearls": ["teal", "sky", "gold"], "ribbon": ["pink", "purple", "teal"],
                   "landscape": ["green", "teal", "sky"], "blocks": ["orange", "blue", "cream"], "type": ["red", "blue", "gold"], "orbit": ["purple", "blue", "lime"], "petals": ["pink", "red", "purple"]}
        colour = rng.choice(natural[k["scene"]])
    return text, a_plan(rng, kind, name, place, feeling, colour, dark, whole, asked)


def write(lines):
    return "\n".join(f"{key}: {value}" for key, value in lines)


def a_change(rng, plan):
    """Returns (request, changed lines)."""
    get = dict(plan)
    k = KINDS[get["kind"]]
    mode, feeling, colour = get["look"].split()
    offers = [v for key, v in plan if key == "offer"]
    roll = rng.randrange(13)
    if roll <= 1:
        new = rng.choice([c for c in COLOURS if c != colour])
        ask = rng.choice(["make it {}", "change the colour to {}", "use {} instead", "i want {}", "can it be {}?", "try {}", "more {}", "{} would be better"]).format(new)
        return ask, [("look", f"{mode} {feeling} {new}")]
    if roll == 2:
        new = "light" if mode == "dark" else "dark"
        return rng.choice(["make it {}", "use a {} background", "can we go {}?", "try the {} version", "{} mode please"]).format(new), [("look", f"{new} {feeling} {colour}")]
    if roll == 3:
        new = rng.choice([f for f in FEELINGS if f != feeling])
        return rng.choice(["make it more {}", "it should feel {}", "can it be {}?", "i want it {}"]).format(rng.choice(FEELINGS[new][:1] + FEELINGS[new][3:])), [("look", f"{mode} {new} {colour}")]
    if roll in (4, 5):
        others = sorted((h for h in k["heads"] if h != get["headline"]), key=len)
        if roll == 4:
            return rng.choice(["shorter headline", "make the headline shorter", "the title is too long", "cut the headline down"]), [("headline", others[0])]
        return rng.choice(["another headline", "i don't like the headline", "try a different title", "change the headline", "give me a better headline"]), [("headline", rng.choice(others))]
    if roll == 6:
        words = rng.choice([rng.choice(rng.choice(list(KINDS.values()))["heads"]), f"Welcome to {get['name']}" if get["name"] != "none" else "Good to see you", "Made for you"])
        return rng.choice(["change the headline to {}", "headline should say {}", 'make the title "{}"', "the headline must be: {}"]).format(words), [("headline", words)]
    if roll == 7:
        new = a_name(rng)
        return rng.choice(["the name is {}", "we are called {}", "change the name to {}", "rename it to {}"]).format(new), [("name", new)]
    if roll == 8:
        pages = get["pages"].split(", ")
        if len(pages) == 1:
            return rng.choice(["build the whole website", "make it a full website", "add the other pages", "i want all the pages"]), [("pages", ", ".join(["Home", *k["pages"], "Contact"]))]
        extra = rng.choice([p for p in ["Prices", "Gallery", "Questions", "About", "Reviews"] if p not in pages])
        return rng.choice(["add a {} page", "i also need a {} page", "can you add {}?"]).format(extra.lower()), [("pages", ", ".join([*pages[:-1], extra, pages[-1]]))]
    if roll == 9 and "," in get["pages"]:
        pages = get["pages"].split(", ")
        gone = rng.choice(pages[1:])
        return rng.choice(["remove the {} page", "drop the {} page", "i don't need {}"]).format(gone.lower()), [("pages", ", ".join(p for p in pages if p != gone))]
    if roll == 10:
        new = rng.choice(["Call us", "Book now", "Get started", "Say hello", "Order now", "Visit us", "Message us"])
        return rng.choice(["the button should say {}", "change the button to {}", "button text: {}"]).format(new), [("button", new)]
    if roll == 11:
        left = [o for o in k["offers"] if not any(x.startswith(o[0] + ":") for x in offers)]
        if left and len(offers) < 4:
            t, s = rng.choice(left)
            return rng.choice(["also mention {}", "add {}", "we also do {}", "include {} too"]).format(lower(t)), [("offer", o) for o in [*offers, f"{t}: {s}."]]
    say = "That's not something I can add yet. I can change the colours, words, feeling, sections and pages."
    return rng.choice(["add online payments", "add a login page", "connect it to my database", "add a chat bot", "let people pay by card", "add a shopping cart", "make an app out of it", "add user accounts"]), [("say", say)]


def rows(count, seed=11, kinds=None):
    rng = random.Random(seed)
    kinds = kinds or [k for k in KINDS if k not in HELD_OUT]
    out = []
    for i in range(count):
        brief, plan = a_brief(rng, kinds)
        messages, given = [{"role": "user", "content": brief}, {"role": "assistant", "content": write(plan)}], {}
        for _ in range(rng.choice([0, 1, 1, 2, 3])):
            ask, change = a_change(rng, plan)
            messages += [{"role": "user", "content": ask}, {"role": "assistant", "content": write(change)}]
            if change[0][0] != "say":  # the page keeps one up-to-date plan, so the next request sees that
                plan = merge(plan, change)
                out.append({"messages": messages, "code": True, **given})
                messages = [messages[0], {"role": "assistant", "content": write(plan)}]
                given = {"given": True}  # a changed plan is there to be read, not to be learned as the answer to the brief
        if len(messages) > 2 or not out or out[-1]["messages"][0] is not messages[0]:
            out.append({"messages": messages, "code": True, **given})
    return out
