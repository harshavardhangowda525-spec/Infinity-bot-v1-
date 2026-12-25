"""Lessons with long messages: 100 to 1,000 words, where the owner's own details have to end up on the page."""
import random
import re

from data.coding import a_change, homepage, inner
from data.coding import lessons as short_lessons
from data.trades import HELD_OUT, KINDS
from data.websites import a_brief, lower
from infinity_bot.edits import apply, changed_lines

PEOPLE = "Asha Ravi Meera Karthik Fatima John Maria Tom Priya Sunil Grace Daniel Leela Omar Sofia Vikram Anna Joseph Divya Samuel Nadia Peter Lakshmi Hugo Farah Imran Kavya Ben Ruth Naveen".split()
ROADS = "Temple Station Church Market Lake Hill Park Mill River Garden School Bridge College Museum Tank".split()
TITLES = ["{}", "{}", "{}", "Weekend {}", "Private {}", "{} for beginners", "{} for families", "Express {}", "{} for groups", "Evening {}"]
TELL = ["{who} looks after this and it takes about {n} minutes", "from {c}{price}, and nothing is added later", "{c}{price} for one, {c}{more} for two", "ready in {d} days, or the same day if you ask early",
        "open to everyone, with space for {n} people at a time", "the one people come back for, at {c}{price}", "every {day} and {day2}, from {h} in the morning", "made for people who have never tried it before",
        "{who} has done this for {y} years", "you can book it for {n} minutes or a whole afternoon", "includes a free first visit and a follow-up after {d} days", "only {n} places each week, so book early",
        "we come to you anywhere within {n} kilometres", "{c}{price}, with a discount for students", "planned with you first, then done in {d} days"]
HEADS = ["Come as you are", "Worth the walk", "Made on {road} Road", "Since {year}, still curious", "{who} will see you now", "Done properly, every time", "Good things take {n} minutes", "Your {day} just got better", "Small place, big heart", "Ask for {who}"]
QUOTES = ["I came once and I have been coming back for {y} years", "{who} remembered my name on the second visit", "Honest, quick and fairly priced", "The best decision I made this year", "They finished in {d} days, just as they promised",
          "My whole family comes here now", "I was nervous and {who} made it easy", "You can tell that they care", "I drive {n} minutes to get here and it is worth it", "Nobody else explained it so clearly"]
STORY = ["{who} started {b} in {year} with one small room and a borrowed table.", "We are a family business, and {who} still opens the door every morning.", "It began in {year}, when {who} left an office job to do this full time.",
         "{who} and {who2} met in {year} and have run the place together ever since.", "There are {n} of us now, but in {year} it was only {who}."]
FILLER = {
    "who comes": ["Most of our customers live or work nearby.", "A lot of them are between 25 and 45 and find us on their phone.", "Many come because a friend told them about us.", "We also get visitors who are only in town for a few days.", "Parents often come with their children, so it should be easy to use with one hand.",
                  "Older customers told us that they find most websites hard to read.", "Some people are nervous the first time, and I want them to feel welcome."],
    "why now": ["Right now we only have a page on social media and people keep asking the same questions.", "Our old website was made years ago and nobody can update it any more.", "We lose customers because they can't find out what we do.", "I tried to make one myself and gave up after two evenings.",
                "People call us just to ask if we are open.", "We are growing this year and need to look the part.", "A new place opened down the road with a very nice website, and I don't want to fall behind."],
    "how it should look": ["I don't want it to look like every other website.", "Please keep the text big enough to read.", "Some movement is good, but it should not be annoying.", "I like lots of empty space.", "It has to look good on a phone, because that is where people will see it.",
                           "No stock photos of people shaking hands, please.", "I want people to remember it after they close it.", "Big words, few words.", "It should feel like walking into our place."],
    "what matters to us": ["We would rather do a few things well than many things badly.", "We answer every message the same day.", "We never push people to buy something they don't need.", "Being on time matters a lot to us.", "We buy from people nearby whenever we can.",
                           "If something goes wrong, we put it right and we don't argue about it.", "We know most of our regulars by name.", "We try not to waste anything."],
    "what people should do": ["When someone opens the page, they should understand what we do in a few seconds.", "After that they should be able to contact us without searching for it.", "I don't need online payment for now.", "I don't need a login or anything complicated.", "Maybe later we will add a blog, but not now.",
                              "It is fine if people have to call us to book.", "I will send photos later."],
    "other things": ["My cousin said that I should ask for all of this in one message, so here it is.", "Sorry if this is long, I wanted to tell you everything.", "I have probably forgotten something.", "If anything is unclear, choose what you think is best.", "I'm not good with computers, so please keep it simple for me.",
                     "I talked about this with the whole team last week.", "We have waited for this for a long time.", "I'm looking forward to seeing it."]}
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


def facts(rng, brand):
    day, day2 = rng.sample(DAYS, 2)
    who, who2 = rng.sample(PEOPLE, 2)
    price = rng.choice([rng.randint(5, 95), rng.randint(2, 60) * 50])
    return dict(who=who, who2=who2, b=brand, day=day, day2=day2, road=rng.choice(ROADS), year=rng.randint(1975, 2025), n=rng.randint(4, 90), d=rng.randint(2, 21), y=rng.randint(2, 30), h=rng.randint(6, 11),
                c=rng.choice(["₹", "₹", "$", "£", "€"]), price=price, more=round(price * 1.8))


def a_long_brief(rng, kinds, words):
    """(message, plan, details, quotes): a message of about this many words, and what the page has to say."""
    short, plan = a_brief(rng, kinds)
    get = dict(plan)
    brand = get["name"] if get["name"] != "none" else "our place"
    money = facts(rng, brand)["c"]
    fill = lambda text: (lambda t: t[0].upper() + t[1:])(text.format(**{**facts(rng, brand), "c": money}))
    # what they offer, in the owner's words
    offers = []
    for title, said in (v.rstrip(".").split(": ", 1) for k, v in plan if k == "offer"):
        offers.append((rng.choice(TITLES).format(title if title[:2].isupper() else lower(title)), fill(rng.choice(TELL)) if rng.random() < .8 else said))
    others = [o for o in KINDS[get["kind"]]["offers"] if not any(lower(o[0]) in t.lower() for t, _ in offers)]
    for title, _ in rng.sample(others, min(len(others), rng.choice([0, 0, 1, 2]))):
        offers.append((title, fill(rng.choice(TELL))))
    offers = [(t[0].upper() + t[1:], s) for t, s in offers]
    head = fill(rng.choice(HEADS)) if rng.random() < .5 else ""
    details = {}
    town = get["place"] if get["place"] != "none" else rng.choice(["Pune", "Leeds", "Austin"])
    if rng.random() < .75:
        details["Your phone number"] = rng.choice([f"+91 {rng.randint(70000, 99999)} {rng.randint(10000, 99999)}", f"0{rng.randint(20, 89)} {rng.randint(1000, 9999)} {rng.randint(1000, 9999)}", f"+44 {rng.randint(7000, 7999)} {rng.randint(100000, 999999)}"])
    if rng.random() < .6:
        details["Your email"] = f"{rng.choice(['hello', 'info', 'contact', 'hi', 'bookings'])}@{re.sub('[^a-z]', '', brand.lower())}.{rng.choice(['com', 'in', 'co.uk', 'shop'])}"
    if rng.random() < .7:
        details["Your address"] = f"{rng.randint(1, 240)} {rng.choice(ROADS)} {rng.choice(['Road', 'Street', 'Lane'])}, {town}"
    if rng.random() < .7:
        a, b = rng.choice([("Monday", "Saturday"), ("Monday", "Friday"), ("Tuesday", "Sunday")])
        details["Your opening hours"] = f"{a} to {b}, {rng.randint(6, 11)} am to {rng.randint(4, 10)} pm"
    quotes = [(fill(q), rng.choice(PEOPLE)) for q in rng.sample(QUOTES, rng.choice([0, 0, 2, 3]))]
    # how it is told
    titled = rng.random() < .45
    parts = []
    style = rng.randrange(3)
    listed = {0: "\n".join(f"- {t}: {s}" for t, s in offers), 1: "\n".join(f"{i}. {t}. {s}." for i, (t, s) in enumerate(offers, 1)), 2: " ".join(f"{rng.choice(['There is', 'We have', 'We do', 'Then there is'])} {lower(t) if not t[:2].isupper() else t}: {lower(s) if s.split()[0] not in PEOPLE else s}." for t, s in offers)}[style]
    parts.append(("What we do", rng.choice(["This is what we offer.", "Here is what we do.", "Please put these on the page."]) + ("\n" if style < 2 else " ") + listed))
    if head:
        parts.append(("Headline", rng.choice(['The headline should be "{}".', 'At the top, write "{}".', "I want it to say {} in big letters."]).format(head)))
    if details:
        say = {"Your phone number": ["Our phone number is {}.", "Phone: {}.", "Call us on {}."], "Your email": ["Our email is {}", "Email: {}", "People can write to {}"], "Your address": ["We are at {}.", "Address: {}.", "You find us at {}."], "Your opening hours": ["We are open {}.", "Opening hours: {}.", "Hours: {}."]}
        parts.append(("Contact", rng.choice([" ", "\n"]).join(rng.choice(say[k]).format(v) for k, v in details.items())))
    if quotes:
        parts.append(("What customers say", "\n".join(f'"{q}" - {w}' for q, w in quotes)))
    parts.append(("Our story", fill(rng.choice(STORY))))
    count = lambda: len(short.split()) + sum(len(t.split()) + len(b.split()) for t, b in parts)
    spare = [(topic, s) for topic, some in FILLER.items() for s in some]
    rng.shuffle(spare)
    extra = {}
    while count() + sum(len(s.split()) for v in extra.values() for s in v) < words and spare:
        topic, s = spare.pop()
        extra.setdefault(topic, []).append(s)
    parts += [(topic.capitalize(), " ".join(v)) for topic, v in extra.items()]
    while count() < words:  # very long messages also tell more of the story
        parts.append(("More about us", " ".join(fill(s) for s in rng.sample(STORY, 2) + rng.sample([q + "." for q in QUOTES], 2))))
    rng.shuffle(parts)
    text = "\n\n".join([short] + [f"{t}{rng.choice([':', ''])}\n{b}" if titled else b for t, b in parts])
    if rng.random() < .2:
        first, *rest = text.split("\n\n")
        text = "\n\n".join([*rest, first])
    new = []
    for k, v in plan:
        if k == "headline" and head:
            v = head
        if k == "offer":
            if offers:
                new += [("offer", f"{t}: {s}.") for t, s in offers]
                offers = []
            continue
        new.append((k, v))
    return text, new, details, quotes


def put(code, details):
    for gap, value in details.items():
        code = code.replace(f'<p class="todo">{gap}</p>', f"<p>{value}</p>")
    return code


def with_quotes(p, code, quotes):
    """Adds the customers' words before the end of the page."""
    if not quotes:
        return code
    css = [".say{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:4vw}", f".say p{{font:{p.face[1]} clamp(24px,3vw,40px)/1.2 {p.face[0]};margin-bottom:16px}}", ".say span{color:var(--hot)}"]
    body = '<section class="say">\n' + "\n".join(f"<div><p>{q}.</p><span>{w}</span></div>" for q, w in quotes) + "\n</section>\n"
    code = code.replace("\nfooter{", "\n" + "\n".join(css) + "\nfooter{", 1)
    at = re.search(r'<section class="end', code).start()
    return code[:at] + body + code[at:]


def lessons(count, seed=11):
    rng = random.Random(seed)
    kinds = [k for k in KINDS if k not in HELD_OUT]
    out = []
    while len(out) < count:
        words = round(rng.choice([rng.uniform(100, 250), rng.uniform(100, 250), rng.uniform(250, 500), rng.uniform(500, 1000)]))
        text, plan, details, quotes = a_long_brief(rng, kinds, words)
        p, code = homepage(plan, rng.randrange(10 ** 9))
        code = put(with_quotes(p, code, quotes), details)
        talk = [{"role": "user", "content": text}, {"role": "assistant", "content": code}]
        roll = rng.random()
        if len(p.pages) > 1 and roll < .5:
            title = rng.choice([*p.pages[1:], "Contact"])
            talk += [{"role": "user", "content": f"Write the {title} page."}, {"role": "assistant", "content": put(inner(p, title, rng.random()), details)}]
        elif roll < .75:
            ask, new = a_change(rng, p, code)
            lines = changed_lines(code, new)
            if lines and apply(code, lines) == new and len(lines) < 900:
                talk += [{"role": "user", "content": ask}, {"role": "assistant", "content": lines}]
        out.append({"messages": talk, "code": True})
    return out


def main():
    """Writes data/train_long.jsonl: long messages, with some short ones and ordinary talk so that Infi keeps those too."""
    import json
    from pathlib import Path
    here = Path(__file__).parent
    with open(here / "train_code.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    rng = random.Random(2)
    old = short_lessons(900, seed=77) + rng.sample([r for r in rows if not r.get("code")], 350)
    new = lessons(350, seed=12)
    with open(here / "train_long.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in new + old)
    print(len(new), "long,", len(old), "others")


if __name__ == "__main__":
    main()
