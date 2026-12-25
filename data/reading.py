"""Lessons for looking things up and doing sums. Every library answer here is copied from the article Infi sees."""
import json
import random
import re
import sqlite3
import zlib

from infinity_bot.library import Library, plain, sentences
from infinity_bot.tools import work_out

DATE = r"(\d{1,2} [A-Z][a-z]+ \d{4}|[A-Z][a-z]+ \d{1,2}, \d{4})"
BORN = re.compile(r"^([^()]{3,50}?)\s*\((?:[^()]*?\bborn )?" + DATE + r"(?:\s*[–-]\s*" + DATE + r")?[^()]*\)")
BY = re.compile(r"\b(directed|written|painted|founded|built|designed|discovered|invented|created|composed|developed) by ([A-Z][\w.'-]+(?: (?:de|van|von|da|al|bin|[A-Z][\w.'-]*)){0,3})")
IN = re.compile(r"\b(founded|released|built|opened|established|completed|created|published|formed) in (?:[A-Z][a-z]+ )?(\d{4})\b")
PEOPLE = re.compile(r"\b(?:population (?:of|was|is)(?: about| around| over)?|has a population of(?: about| around| over)?) ([\d,]{4,}|[\d.]+ million)")
CAPITAL = re.compile(r"\b(?:[Ii]ts )?capital(?: city)? is ([A-Z][\w'-]+(?: [A-Z][\w'-]+)?)")


def call(name, **arguments):
    return {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": name, "arguments": arguments}}]}


def turn(ask, query, result, answer):
    return [{"role": "user", "content": ask}, call("look_up", query=query),
            {"role": "tool", "content": json.dumps(result, ensure_ascii=False)}, {"role": "assistant", "content": answer}]


def tidy(sentence):
    s = re.sub(r"\s*\([^()]*\)", "", sentence)
    return re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s+", " ", s)).strip()


def articles(library, rng, count):
    """Well-known subjects have long articles, so take those."""
    db = library.open()
    rows = db.execute("SELECT title, body FROM page WHERE size > 3500 ORDER BY size DESC LIMIT 24000").fetchall()
    db.close()
    rng.shuffle(rows)
    for title, body in rows[:count]:
        if not re.search(r"\d{3,}|^(January|February|March|April|May|June|July|August|September|October|November|December)\b|season|Season|championship", title):
            yield re.sub(r"\s*\([^()]*\)$", "", title), zlib.decompress(body).decode()


def questions(title, body, rng):
    """(question, search words, answer, proof that must be in what Infi reads) for one article."""
    first = sentences(body)[0]
    clean, who = tidy(first), BORN.match(first)
    found = []
    if 40 < len(clean) < 230 and re.search(r"\b(is|are|was|were)\b", clean) and clean.endswith("."):
        person = bool(who) or "(born" in first
        asks = ["who is {}?", "who was {}?", "tell me about {}", "who's {}"] if person else ["what is {}?", "tell me about {}", "what's {}", "explain {}", "what do you know about {}?", "look up {}"]
        found.append((rng.choice(asks).format(title), title, clean, first[:40]))
    if who:
        born, died = who[2], who[3]
        found.append((rng.choice(["when was {} born?", "what is {}'s date of birth?", "{} birthday"]).format(title), f"{title} born", f"{title} was born on {born}.", born))
        if died:
            found.append((rng.choice(["when did {} die?", "what year did {} die"]).format(title), f"{title} died", f"{title} died on {died}.", died))
    for place, sentence in enumerate(sentences(body)[:12]):
        about = title.lower() in sentence.lower() or sentence.startswith(("It ", "The film", "The book", "The city", "The country", "The company"))
        if not about or len(sentence) > 260:
            continue
        for m in BY.finditer(sentence):
            found.append((rng.choice([f"who {m[1]} {{}}?".replace("directed", "directed"), f"{{}} was {m[1]} by who?"]).format(title), f"{title} {m[1]} by", f"{title} was {m[1]} by {m[2].rstrip('.')}.", m[0]))
        for m in IN.finditer(sentence) if place < 2 else ():
            found.append((f"when was {title} {m[1]}?", f"{title} {m[1]}", f"{title} was {m[1]} in {m[2]}.", m[0]))
        for m in PEOPLE.finditer(sentence):
            found.append((rng.choice(["what is the population of {}?", "how many people live in {}?"]).format(title), f"{title} population", f"{title} has a population of about {m[1]}.", m[1]))
        for m in CAPITAL.finditer(sentence):
            found.append((f"what's the capital of {title}?", f"{title} capital", f"The capital of {title} is {m[1]}.", m[0]))
    return found


UNSAID = [("how tall is {}?", "height"), ("who is {} married to?", "married"), ("how much money does {} have?", "net worth"), ("what is {}'s favourite food?", "favourite food"),
          ("how much does {} cost?", "price"), ("what colour is {}?", "colour"), ("what is {}'s phone number?", "phone number")]


def typed(text, rng):
    roll = rng.random()
    return text.lower() if roll < .35 else text[0].upper() + text[1:] if roll < .8 else text.rstrip("?")


def reading(count, seed=5):
    rng, library, out, kinds = random.Random(seed), Library(), [], {}
    for title, body in articles(library, rng, 24000):
        found = questions(title, body, rng)
        rng.shuffle(found)
        # Keep a mix: "what is" questions would otherwise be most of it.
        found = [f for f in found if kinds.get(f[1][len(title):], 0) < count * (.4 if f[1] == title else .13)]
        if not found:
            continue
        chat, picked = [], found[:rng.choice([1, 1, 1, 2])]
        for i, (ask, query, answer, proof) in enumerate(picked):
            result = library.find(query)
            if not result or proof not in result["text"]:
                continue
            if i and chat and rng.random() < .7:
                ask = ask.replace(title, "it" if "born" not in query and "died" not in query else "they").replace("they's", "their").replace("it's date", "its date").replace("was they", "were they")
            chat += turn(typed(ask, rng), query, result, answer)
            kinds[query[len(title):]] = kinds.get(query[len(title):], 0) + 1
        if not chat and rng.random() < .1 or chat and rng.random() < .1:
            ask, extra = rng.choice(UNSAID)
            result = library.find(f"{title} {extra}")
            if result and extra.split()[-1] not in result["text"].lower():
                chat = turn(typed(ask.format(title), rng), f"{title} {extra}", result, f"My library has an article on {result['title']}, but it doesn't say that.")
        if chat:
            out.append(chat)
        if len(out) >= count:
            break
    for name in ["Blorvik Tannen", "the Quimble Accord", "Zandrel Moor", "Prof. Ithel Vask", "the Orrin Paradox", "Tessaly Brund", "the Vexmoor tower", "Karvo Plim"] * 5:
        ask = rng.choice(["who is {}?", "what is {}?", "tell me about {}", "when was {} born?"]).format(name)
        out.append(turn(typed(ask, rng), name, {"error": "nothing found"}, rng.choice([f"I couldn't find anything about {name} in my library.", f"My library has nothing on {name}. Could you check the spelling?"])))
    return [{"messages": chat} for chat in out]


def number(x):
    return f"{x:,}" if abs(x) >= 1000 else f"{x}"


def sums(count, seed=6):
    rng, out = random.Random(seed), []
    things = ["shirt", "phone", "bag", "book", "ticket", "chair", "pair of shoes", "lamp", "bike", "watch"]
    money = ["rupees", "dollars", "euros", "pounds"]
    for _ in range(count):
        a, b, c = rng.randint(12, 990), rng.randint(3, 97), rng.randint(2, 12)
        big, pc, t, m = rng.randint(4, 400) * 50, rng.choice([5, 8, 10, 12, 15, 18, 20, 25, 30, 40, 50, 75]), rng.choice(things), rng.choice(money)
        options = [
            (["what is {a} times {b}?", "{a} x {b}", "{a}*{b}", "multiply {a} by {b}"], "{a}*{b}", "{a} times {b} is {r}."),
            (["what is {a} plus {b}?", "{a} + {b}", "add {a} and {b}"], "{a}+{b}", "{a} plus {b} is {r}."),
            (["what's {a} minus {b}?", "{a} - {b}", "take {b} away from {a}"], "{a}-{b}", "{a} minus {b} is {r}."),
            (["{a} divided by {c}", "what is {a} / {c}?", "divide {a} by {c}"], "{a}/{c}", "{a} divided by {c} is {r}."),
            (["what is {pc}% of {big}?", "{pc} percent of {big}", "find {pc}% of {big}"], "{big}*{pc}/100", "{pc}% of {big} is {r}."),
            (["a {t} costs {big} {m} and is {pc}% off. what do i pay?", "{pc}% discount on a {big} {m} {t}, final price?", "how much is a {big} {m} {t} after {pc}% off?"], "{big}*(100-{pc})/100", "You pay {r} {m}. That's {big} {m} with {pc}% taken off."),
            (["a {t} is {big} {m} plus {pc}% tax. what's the total?", "add {pc}% tax to {big} {m}"], "{big}*(100+{pc})/100", "The total is {r} {m}. That's {big} {m} with {pc}% added."),
            (["split a bill of {big} {m} between {c} people", "{c} friends share {big} {m} equally. how much each?"], "{big}/{c}", "Each person pays {r} {m}."),
            (["i buy {c} {t2} at {b} {m} each. what's the total?", "how much are {c} {t2} at {b} {m} each?"], "{c}*{b}", "The total is {r} {m}: {c} at {b} {m} each."),
            (["i earn {big} {m} a month. how much is that a year?", "{big} {m} per month, what is it yearly?"], "{big}*12", "That's {r} {m} a year."),
            (["a car goes {b} km an hour for {c} hours. how far does it go?", "how far do i get in {c} hours at {b} km/h?"], "{b}*{c}", "That's {r} km."),
            (["i had {a} {t2}, sold {b2} and bought {c}. how many now?", "start with {a}, lose {b2}, gain {c}. what's left?"], "{a}-{b2}+{c}", "You have {r} now."),
            (["simple interest on {big} {m} at {pc2}% for {c} years?", "how much interest do i get on {big} {m} at {pc2}% simple interest over {c} years"], "{big}*{pc2}*{c}/100", "The interest is {r} {m} over {c} years."),
            (["convert {b} miles to km", "how many km is {b} miles?"], "{b}*1.609", "{b} miles is about {r} km."),
            (["convert {b} kg to pounds", "{b} kg in lbs"], "{b}*2.205", "{b} kg is about {r} pounds."),
            (["what is {b} celsius in fahrenheit?", "convert {b}°C to °F"], "{b}*9/5+32", "{b}°C is {r}°F."),
            (["what is {b} squared?", "square of {b}"], "{b}**2", "{b} squared is {r}."),
            (["average of {a}, {b} and {c}", "what's the mean of {a}, {b}, {c}?"], "({a}+{b}+{c})/3", "The average is {r}.")]
        asks, expression, answer = rng.choice(options)
        fill = dict(a=a, b=b, c=c, big=big, pc=pc, pc2=rng.randint(2, 12), t=t, t2=re.sub("pair of shoes", "shoe", t).replace("watch", "watche") + "s", m=m, b2=rng.randint(1, a - 1))
        expression = expression.format(**fill)
        result = work_out(expression)
        ask = rng.choice(asks).format(**fill)
        out.append({"messages": [{"role": "user", "content": typed(ask, rng) if "°" not in ask else ask}, call("calculate", expression=expression), {"role": "tool", "content": json.dumps({"result": result})},
                                 {"role": "assistant", "content": answer.format(**{**fill, "r": number(result)})}]})
    return out
