"""Lessons on changing a website exactly as asked: one thing or several at once, and nothing else."""
import random
import re

from data.coding import COLOURS, FACES, colours, homepage
from data.long_briefs import PEOPLE, QUOTES, ROADS, TELL, facts
from data.trades import HELD_OUT, KINDS
from data.websites import a_brief, a_name
from infinity_bot.edits import apply, changed_lines

LINES = ["Open late on Fridays", "Made with care, every day", "Your place for good things", "Honest work at honest prices", "We are glad that you are here", "Good service since day one", "Come in and look around",
         "Simple, quick and friendly", "Everything you need in one place", "Small team, serious work", "Now taking new customers", "Ask us anything", "Better every single time", "Built for busy people", "Where the neighbours go", "Fresh ideas every week"]
SECTIONS = {"Our promise": "If you are not happy, we put it right for free.", "Free delivery": "We deliver for free within five kilometres.", "Gift cards": "Give a friend something they will really use.", "Parking": "There is free parking behind the building.",
            "Our story": "We started small and still know every customer by name.", "New this month": "Ask about our offer for first-time visitors.", "Good to know": "Children are welcome, and so are dogs.", "How to find us": "We are next to the station, on the ground floor."}
BUTTONS = ["Call us", "Book now", "Get started", "Say hello", "Order now", "Visit us", "Message us", "See prices", "Reserve a spot", "Talk to us", "Try it free", "Join today"]


def said(rng, text):
    """The words someone wants on the page, the way people mark them."""
    return rng.choice(['"{}"', '"{}"', "“{}”", "{}", "{}", "'{}'"]).format(text)


def repaint(code, colour, mode, tone):
    was = re.search(r"/\* (\w+), (\w+), (\w+) \*/", code)
    for k, v in colours(colour, mode == "dark", tone).items():
        code = re.sub(rf"^--{k}:#\w+;$", f"--{k}:{v};", code, count=1, flags=re.M)
    return code.replace(was[0], f"/* {colour}, {mode}, {was[3]} */", 1)


def offers_in(code):
    """The rows that hold what the business offers: (row, title, words). They are the first ones that follow each other."""
    found = []
    for row in code[code.index("<main>"):].split("\n"):
        got = re.fullmatch(r"(?:<article>|<div>|<li>|<details(?: open)?>)<(h2|h3|summary)>(.*?)</\1><p>(.*?)</p>(?:</article>|</div>|</li>|</details>)", row)
        if got:
            found.append((row, got[2], got[3]))
        elif found:
            break
    return found


# Each kind of change: (what people say, the new code), or None where the page has no such thing.
def colour(rng, p, code):
    now = re.search(r"/\* (\w+), (\w+),", code)
    new = rng.choice([c for c in COLOURS if c != now[1]])
    return rng.choice(["make it {}", "change the colour to {}", "use {} instead", "I want {}", "make the main colour {}", "switch the colour to {}", "{} instead of " + now[1], "the colour should be {}"]).format(new), repaint(code, new, now[2], rng.random())


def mode(rng, p, code):
    now = re.search(r"/\* (\w+), (\w+),", code)
    new = "light" if now[2] == "dark" else "dark"
    return rng.choice(["make it {}", "use a {} background", "make the background {}", "go {}", "I want a {} page", "turn it to {} mode"]).format(new), repaint(code, now[1], new, rng.random())


def exact_colour(rng, p, code):
    new = "#" + "".join(rng.choice("0123456789abcdef") for _ in range(6))
    part, words = rng.choice([("hot", ["use {} as the main colour", "main colour {}", "the buttons should be {}", "make the accent {}"]), ("bg", ["background {}", "make the background {}", "set the background colour to {}"]), ("ink", ["text colour {}", "make the text {}"])])
    shown = rng.choice([new, new.upper()])
    return rng.choice(words).format(shown), re.sub(rf"^--{part}:#\w+;$", f"--{part}:{new};", code, count=1, flags=re.M)


def headline(rng, p, code):
    new = rng.choice(LINES + [h for k in KINDS.values() for h in k["heads"]])
    old = re.search(r"<h1>.*</h1>", code)[0]
    return rng.choice(["change the headline to {}", "the headline should say {}", "make the title {}", "headline: {}", "put {} as the headline", "I want the big text to say {}", "replace the headline with {}"]).format(said(rng, new)), code.replace(old, f"<h1>{new}</h1>", 1)


def headline_size(rng, p, code):
    size = re.search(r"^h1\{font-size:clamp\((\d+)px,([\d.]+)vw,(\d+)px\)\}$", code, re.M)
    if not size:
        return None
    up = rng.random() < .5
    k = 1.25 if up else .75
    new = f"h1{{font-size:clamp({round(int(size[1]) * k)}px,{round(float(size[2]) * k, 1):g}vw,{round(int(size[3]) * k)}px)}}"
    return rng.choice(["bigger headline", "make the headline bigger", "the title should be larger", "increase the headline size"] if up else ["smaller headline", "make the headline smaller", "the title is too big", "shrink the headline"]), code.replace(size[0], new, 1)


def text_size(rng, p, code):
    up = rng.random() < .7
    old = re.search(r"font:(\d+)px/1.6 Figtree", code)
    if not old:
        return None
    return rng.choice(["make the text bigger", "bigger text please", "the text is too small", "increase the font size"] if up else ["make the text smaller", "the text is too big", "smaller text"]), code.replace(old[0], f"font:{int(old[1]) + (3 if up else -2)}px/1.6 Figtree", 1)


def tagline(rng, p, code):
    old = re.search(r"</h1>\n<p>(.*)</p>", code)
    if not old:
        return None
    new = rng.choice(LINES) + "."
    return rng.choice(["change the text under the headline to {}", "below the headline write {}", "the line under the title should be {}", "replace the small text under the headline with {}"]).format(said(rng, new)), code.replace(old[0], f"</h1>\n<p>{new}</p>", 1)


def name(rng, p, code):
    old, new = re.search(r"<nav>[\s\S]*?<b>(.*?)</b>", code)[1], a_name(rng)
    return rng.choice(["the name is {}", "we are called {}", "change the name to {}", "rename it to {}", "our business is called {}", "the name should be {}"]).format(new), code.replace(old, new)


def button(rng, p, code):
    old = re.search(r'<a class="btn"[^>]*>(.*?)</a>', code)
    if not old:
        return None
    new = rng.choice(BUTTONS)
    return rng.choice(["the button should say {}", "change the button to {}", "button text: {}", "make the buttons say {}", "rename the button to {}"]).format(said(rng, new)), re.sub(rf'(<a class="(?:btn|go)"[^>]*>){re.escape(old[1])}</a>', lambda m: f"{m[1]}{new}</a>", code)


def button_shape(rng, p, code):
    old = re.search(r"border-radius:(\d+)px;text-decoration:none", code)
    if not old:
        return None
    round_ = int(old[1]) < 40
    return rng.choice(["round buttons", "make the button round", "rounder buttons"] if round_ else ["square buttons", "make the button square", "sharp corners on the buttons"]), code.replace(old[0], f"border-radius:{99 if round_ else 0}px;text-decoration:none", 1)


def phone(rng, p, code):
    new = rng.choice([f"+91 {rng.randint(70000, 99999)} {rng.randint(10000, 99999)}", f"0{rng.randint(20, 89)} {rng.randint(1000, 9999)} {rng.randint(1000, 9999)}", f"{rng.randint(7000000000, 9999999999)}"])
    gap = '<p class="todo">Your phone number</p>'
    return (rng.choice(["my phone number is {}", "phone: {}", "add our number {}", "our number is {}", "put {} as the phone number"]).format(new), code.replace(gap, f"<p>{new}</p>", 1)) if gap in code else None


def address(rng, p, code):
    new = f"{rng.randint(1, 240)} {rng.choice(ROADS)} {rng.choice(['Road', 'Street', 'Lane'])}, {rng.choice(['Pune', 'Leeds', 'Austin', 'Mysore', 'Chennai', 'Delhi', 'Cork'])}"
    gap = '<p class="todo">Your address</p>'
    return (rng.choice(["our address is {}", "address: {}", "we are at {}", "add the address {}"]).format(new), code.replace(gap, f"<p>{new}</p>", 1)) if gap in code else None


def email(rng, p, code):
    new = f"{rng.choice(['hello', 'info', 'team', 'contact'])}@{rng.choice(['brightday', 'oakhouse', 'mylittleshop', 'northside', 'riverandco'])}.{rng.choice(['com', 'in', 'shop'])}"
    return rng.choice(["add our email {} at the bottom", "put {} in the footer", "add the email {} to the footer"]).format(new), code.replace("\n</footer>", f"\n<p>{new}</p>\n</footer>", 1)


def some_words(rng):
    text = rng.choice(TELL).format(**facts(rng, "the shop"))
    return text[0].upper() + text[1:] + "."


def offer_words(rng, p, code):
    rows = offers_in(code)
    if not rows:
        return None
    row, title, old = rng.choice(rows)
    new = some_words(rng)
    return rng.choice(["{t} should say {n}", "change the text of {t} to {n}", "under {t} write {n}", "for {t}, write {n}"]).format(t=rng.choice([title, title.lower()]), n=said(rng, new)), code.replace(row, row.replace(f"<p>{old}</p>", f"<p>{new}</p>"), 1)


def offer_price(rng, p, code):
    rows = offers_in(code)
    if not rows:
        return None
    row, title, old = rng.choice(rows)
    cost = f"{rng.choice(['₹', '₹', '$', '£'])}{rng.choice([rng.randint(5, 99), rng.randint(2, 90) * 50])}"
    return rng.choice(["add the price {c} to {t}", "{t} costs {c}", "{t} is {c}, add that", "put {c} next to {t}"]).format(t=rng.choice([title, title.lower()]), c=cost), code.replace(row, row.replace(f"<p>{old}</p>", f"<p>{old} {cost}</p>"), 1)


def offer_name(rng, p, code):
    rows = offers_in(code)
    if not rows:
        return None
    row, title, _ = rng.choice(rows)
    new = rng.choice([o[0] for k in KINDS.values() for o in k["offers"] if o[0] != title])
    return rng.choice(["rename {t} to {n}", "change {t} to {n}", "{t} should be called {n}", "replace the title {t} with {n}"]).format(t=title, n=new), code.replace(row, row.replace(f">{title}<", f">{new}<", 1), 1)


def offer_new(rng, p, code):
    rows = offers_in(code)
    if not rows:
        return None
    row, title, old = rows[-1]
    new, words = rng.choice([o for k in KINDS.values() for o in k["offers"] if o[0] != title]) if rng.random() < .5 else (rng.choice(list(SECTIONS)), some_words(rng))
    words = words.rstrip(".") + "."
    made = row.replace("<details open>", "<details>").replace(f">{title}<", f">{new}<", 1).replace(f"<p>{old}</p>", f"<p>{words}</p>")
    return rng.choice(["add {n}: {w}", "also add {n}. {w}", "add another one called {n}. It should say: {w}", "we also offer {n}: {w}"]).format(n=new, w=words), code.replace(row, f"{row}\n{made}", 1)


def offer_gone(rng, p, code):
    rows = offers_in(code)
    if len(rows) < 3:
        return None
    row, title, _ = rng.choice(rows)
    return rng.choice(["remove {t}", "delete {t}", "take out {t}", "we don't do {t} any more, remove it", "get rid of {t}"]).format(t=rng.choice([title, title.lower()])), code.replace(f"{row}\n", "", 1)


def closing(rng, p, code):
    old = re.search(r'(<section class="end[\s\S]*?<h2>)(.*?)(</h2>)', code)
    if not old:
        return None
    new = rng.choice(LINES)
    return rng.choice(["change the last heading to {}", "at the end it should say {}", "the big text at the bottom should be {}", "replace the closing line with {}"]).format(said(rng, new)), code.replace(old[0], f"{old[1]}{new}{old[3]}", 1)


def section_gone(rng, p, code):
    some = [("steps", ["remove the steps", "delete the how it works part", "take out the steps section"]), ("words", ["remove the moving words", "delete the moving strip", "take out the sliding text"])]
    rng.shuffle(some)
    for part, asks in some:
        old = re.search(rf'<(section|div) class="{part}(?: rise)?"[\s\S]*?\n?</\1>\n(?=<section|<div class|</main>)', code)
        if old and old[0].count("<section") <= 1 and "<h1" not in old[0]:
            return rng.choice(asks), code.replace(old[0], "", 1)
    return None


def section_new(rng, p, code):
    title, words = rng.choice(list(SECTIONS.items()))
    at = re.search(r'<section class="end', code)
    if not at:
        return None
    new = f"<section>\n<h2>{title}</h2>\n<p>{words}</p>\n</section>\n"
    return rng.choice(["add a section called {t} that says: {w}", "add a part {t} with the text {w}", "I need a section {t}: {w}", "before the end add {t}: {w}"]).format(t=title, w=words), code[:at.start()] + new + code[at.start():]


def quote_new(rng, p, code):
    at = re.search(r'<section class="end', code)
    if not at:
        return None
    words, who = rng.choice(QUOTES).format(**facts(rng, "the shop")), rng.choice(PEOPLE)
    return rng.choice(['add a review from {who}: "{w}"', '{who} said "{w}", put that on the page', 'add this review: "{w}" - {who}']).format(who=who, w=words), code[:at.start()] + f"<section>\n<h2>“{words}”</h2>\n<p>{who}</p>\n</section>\n" + code[at.start():]


def drawing_gone(rng, p, code):
    old = re.search(r"<svg[\s\S]*?</svg>\n", code)
    return (rng.choice(["remove the drawing", "delete the picture", "no drawing please", "take out the illustration"]), code.replace(old[0], "", 1)) if old and "band" not in code and "one=hero" not in code else None


def drawing_still(rng, p, code):
    old = re.search(r'<g class="(spin|sway|float|puff|beat|draw)">', code)
    return (rng.choice(["stop the drawing from moving", "the drawing should not move", "no movement in the picture", "make the drawing still"]), code.replace(old[0], "<g>")) if old else None


def drawing_size(rng, p, code):
    old = re.search(r"^\.hero svg\{[^}]*max-width:(\d+)px[^}]*\}$", code, re.M)
    if not old:
        return None
    up = rng.random() < .5
    return rng.choice(["make the drawing bigger", "bigger picture", "the drawing is too small"] if up else ["make the drawing smaller", "smaller picture", "the drawing is too big"]), code.replace(old[0], old[0].replace(f"max-width:{old[1]}px", f"max-width:{round(int(old[1]) * (1.3 if up else .7))}px"), 1)


def link_name(rng, p, code):
    links = re.findall(r'<a href="([a-z0-9-]+\.html)">([^<]+)</a>', re.search(r"<nav>[\s\S]*?</nav>", code)[0])
    links = [l for l in links if l[0] not in ("index.html", "contact.html")]
    if not links:
        return None
    file, old = rng.choice(links)
    new = rng.choice(["Our work", "What we do", "Services", "Our people", "Prices", "Shop", "Classes"])
    if new == old:
        return None
    return rng.choice(["in the menu, change {o} to {n}", "rename the menu link {o} to {n}", "the menu should say {n} instead of {o}"]).format(o=old, n=new), code.replace(f'<a href="{file}">{old}</a>', f'<a href="{file}">{new}</a>', 1)


ALL = [colour, colour, mode, exact_colour, exact_colour, headline, headline, headline_size, text_size, tagline, name, button, button_shape, phone, address, email, offer_words, offer_words, offer_price, offer_name, offer_new, offer_new,
       offer_gone, offer_gone, closing, section_gone, section_new, section_new, quote_new, drawing_gone, drawing_still, drawing_size, link_name]


def together(rng, asks):
    if len(asks) == 1:
        return asks[0] + rng.choice(["", "", ".", " please"])
    style = rng.randrange(5)
    if style == 0:
        return "\n".join(f"{i}. {a}" for i, a in enumerate(asks, 1))
    if style == 1:
        return "\n".join(f"- {a}" for a in asks)
    asks = [a.rstrip(".") for a in asks]
    if style == 2:
        return ". ".join(a[0].upper() + a[1:] for a in asks) + "."
    if style == 3:
        return ", ".join(asks[:-1]) + " and " + asks[-1]
    return " and ".join(asks[:2]) + "".join(f". Also {a}" for a in asks[2:])


def a_request(rng, p, code, count):
    """(message, new code) with this many different changes in one message."""
    asks, now, used = [], code, set()
    for _ in range(60):
        if len(asks) == count:
            break
        kind = rng.choice(ALL)
        group = {"mode": "colour", "exact_colour": "colour", "tagline": "headline", "drawing_still": "drawing", "drawing_gone": "drawing", "drawing_size": "drawing"}.get(kind.__name__, kind.__name__.split("_")[0])
        if group in used:
            continue
        got = kind(rng, p, now)
        if got and got[1] != now:
            used.add(group)
            asks.append(got[0])
            now = got[1]
    return together(rng, asks), now


def lessons(count, seed=91, kinds=None):
    rng, out = random.Random(seed), []
    kinds = kinds or [k for k in KINDS if k not in HELD_OUT]
    while len(out) < count:
        text, plan = a_brief(rng, kinds)
        p, code = homepage(plan, rng.randrange(10 ** 9))
        ask, new = a_request(rng, p, code, rng.choice([1, 1, 2, 2, 3, 4]))
        lines = changed_lines(code, new)
        if not lines or apply(code, lines) != new or len(lines) > 1800:
            continue
        out.append({"messages": [{"role": "user", "content": text}, {"role": "assistant", "content": code}, {"role": "user", "content": ask}, {"role": "assistant", "content": lines}], "code": True, "given": True})
    return out
