"""Lessons for finding the answer in a page from the internet, among all the other things it says.

The people, places and numbers are made up, so Infi has to read them: it can't answer from memory.
"""
import json
import random
import re

from data.reading import articles, tidy, turn, typed
from infinity_bot import web
from infinity_bot.library import Library

FIRST = "Mira Arjun Leela Kabir Tomas Elena Oskar Yara Noor Felix Anika Rohan Ingrid Mateo Priya Hugo Sanjay Lucia Devika Pavel Aisha Kiran Marta Idris Naveen Greta Omar Sunita Viktor Meera Joana Harish Selma Dario Kavya Emil Farah Gopal Nadia Ruben".split()
LAST = "Rao Lindqvist Okafor Shetty Moreau Banerjee Castel Haddad Iyer Novak Fernandes Kowal Patil Brandt Menon Sato Duarte Reddy Holm Qureshi Varga Nair Weller Joshi Adeyemi Pinto Kaur Lang Bhat Sorensen Mehta Ruiz Gowda Falk Desai".split()
START = "Kar Vel Mon Tar Bel Nor Sha Lin Dra Ost Mir Pel Ran Cor Sul Hav Zan Tel Bor Ash".split()
END = "avia oria nagar pur stan land ovia adesh mere ford burg ata una esk wick istan".split()
THINGS = "Aurora Falcon Summit Pulse Vertex Horizon Nimbus Comet Atlas Ember Quartz Lotus Zephyr Orbit Cedar Raven".split()
ROLES = [("prime minister", ["prime minister", "pm"]), ("president", ["president"]), ("chief minister", ["chief minister", "cm"]), ("governor", ["governor"]), ("mayor", ["mayor"]), ("king", ["king"]), ("finance minister", ["finance minister"])]
TEAMS = "Royals Titans Warriors Kings Panthers Sharks Giants Rangers Falcons Lions Capitals Stallions".split()


def lessons(count, seed=21):
    rng, library, out = random.Random(seed), Library(), []
    pick = rng.choice
    person = lambda: f"{pick(FIRST)} {pick(LAST)}"
    place = lambda: pick(START) + pick(END)
    number = lambda low, high: f"{rng.randint(low, high):,}"
    # Real sentences to stand around the answer.
    around = []
    for title, body in articles(library, rng, 1500):
        said = [tidy(s) for s in web.sentences(re.sub(r"\s+", " ", body))]
        said = [s for s in said if 50 < len(s) < 230]
        if len(said) > 6:
            around.append((title, said))
    old = lambda: f"{pick(FIRST)} {pick(LAST)}"

    def post():
        role, short = pick(ROLES)
        where, now, before, deputy = place(), person(), old(), old()
        name = f"{role.title()} of {where}"
        opening = f"The {role} of {where} is the head of {pick(['government', 'the state', 'the executive'])} of {where}."
        stated = pick([f"The current {name} is {now}.", f"{role.capitalize()}: {now} ({pick(['INC', 'PPR', 'ND', 'UF', 'BJP'])}). Deputy {role}: {deputy} ({pick(['INC', 'PPR', 'ND'])}).", f"{now} has been the {role} since {rng.randint(2015, 2026)}, after {before} left."])
        extra = [f"{before} was the first {role}, from {rng.randint(1947, 1990)}.", f"Following elections in {rng.randint(2018, 2026)}, the {role} is chosen by the assembly.", f"{old()} held the post for the longest time, {rng.randint(8, 19)} years."]
        said = pick(short)
        ask = pick(["who is the {} of {}?", "who is the current {} of {}", "who's the {} of {} right now?", "{} of {}", "name the {} of {}"]).format(said, where)
        return name if pick([0, 1]) else where, opening, stated, extra, ask, f"{now} is the {role} of {where}."

    def boss():
        firm, now, before = pick(THINGS) + pick([" Motors", " Systems", " Foods", " Air", "soft", " Bank", " Labs"]), person(), old()
        opening = f"{firm} is {pick(['an Indian', 'an American', 'a Swedish', 'a Japanese'])} {pick(['technology', 'car', 'food', 'travel', 'software'])} company based in {place()}."
        role = pick(["CEO", "chairman", "chief executive"])
        stated = pick([f"Key people: {old()} ({'founder' if role != 'founder' else 'director'}) {now} ({role}) {old()} (CFO).", f"In {rng.randint(2015, 2025)}, {now} replaced {before} as {role}.", f"The current {role} of {firm} is {now}."])
        extra = [f"Revenue: US${number(2, 90)} billion ({rng.randint(2023, 2026)}).", f"It was founded by {old()} in {rng.randint(1960, 2010)}.", f"{firm} employs {number(4000, 220000)} people."]
        return firm, opening, stated, extra, pick(["who is the {} of {}?", "who is the current {} of {}", "{} of {}"]).format(role.lower() if role == "chairman" else pick([role, role.lower()]), firm), f"{now} is the {role} of {firm}."

    def won():
        year, a, b = rng.randint(2019, 2027), f"{place()} {pick(TEAMS)}", f"{place()} {pick(TEAMS)}"
        cup = pick(["Premier League", "World Cup", "Champions Trophy", "Super Cup", "Open"])
        short = f"{place()} {cup}"
        event = f"{year} {short}"
        opening = f"The {event} was the {rng.randint(3, 39)}th edition of the {short}, a {pick(['cricket', 'football', 'hockey', 'kabaddi'])} tournament."
        by = pick([f"{rng.randint(2, 9)} wickets", f"{rng.randint(5, 80)} runs", f"{rng.randint(2, 4)}–{rng.randint(0, 1)}"])
        stated = pick([f"Defending champions {a} defeated {b} by {by} in the final to secure their {pick(['second', 'third', 'fourth'])} title.", f"{a} won the final against {b} by {by}, their first title since {rng.randint(1990, 2018)}.", f"The tournament ended with {a} beating {b} by {by} in the final.", f"In the final, {b} lost to {a} by {by}."])
        extra = [f"{person()} was the player of the tournament.", f"{b} finished first in the group stage.", f"It was played at {rng.randint(4, 14)} grounds."]
        return event, opening, stated, extra, pick(["who won the {} {}?", "who won {} {}", "{} {} winner"]).format(short, year), f"{a} won the {event}. They beat {b} by {by} in the final."

    def prize():
        year, who, what = rng.randint(2019, 2027), person(), pick(["Peace Prize", "Book Prize", "Science Medal", "Film Award for Best Actor"])
        full = f"{place()} {what}"
        opening = f"The {year} {full} was awarded to {pick(['jurist', 'writer', 'doctor', 'actor', 'scientist'])} {who}."
        return f"{year} {full}", opening, f"It was announced on {rng.randint(1, 28)} October {year}.", [f"{old()} won it the year before.", f"{old()} and {old()} were also considered."], f"who won the {full} {pick(['in ', ''])}{year}", f"{who} won the {year} {full}."

    def measure():
        name, year = f"{place()} {pick(['Tower', 'Bridge', 'Dam', 'Mountain', 'Fort', 'River'])}", rng.randint(2001, 2025)
        size, other = number(60, 8900), number(60, 8900)
        opening = f"{name} is in {place()}, and is one of the best known sights of the {pick(['region', 'country', 'coast'])}."
        kind = "long" if name.endswith(("River", "Bridge")) else "tall"
        noun = {"long": "length", "tall": "height"}[kind]
        stated = pick([f"It has a total {noun} of {size} m ({number(200, 9000)} ft) and a width of {rng.randint(11, 58)} m.", f"{noun.capitalize()}: {size} m.", f"Its {noun} was measured in {year} as {size} m, not {other} m as was thought before."])
        return name, opening, stated, [f"It opened in {year}.", f"About {number(20000, 900000)} people visit it each year."], pick([f"how {kind} is {{}}?", f"how {kind} is the {{}}", f"{noun} of {{}}", f"what is the {noun} of {{}}?"]).format(name), f"{name} is {size} m {kind}."

    def people():
        name, year, count = place(), rng.randint(2011, 2026), number(20000, 24000000)
        return name, f"{name} is a city in the {pick(['north', 'south', 'east', 'west'])} of {place()}.", pick([f"Population ({year}): {count}.", f"As per the {year} census, the city had a population of {count}.", f"With a population of {count} in {year}, it is the {pick(['third', 'fifth', 'eighth'])} largest city in the country."]), [f"By 1961, it had a population of {number(9000, 90000)}.", f"The city covers {number(40, 900)} square kilometres."], pick(["population of {}", "what is the population of {}?", "how many people live in {}"]).format(name), f"{name} had a population of {count} in {year}."

    def day():
        name, when, maker = f"{pick(THINGS)} {rng.randint(2, 19)}", f"{rng.randint(1, 28)} {pick('January March May July September November'.split())} {rng.randint(2018, 2027)}", f"{pick(THINGS)} {pick(['Studios', 'Electronics', 'Space'])}"
        kind = pick(["phone", "film", "spacecraft", "game"])
        done = {"phone": "released", "film": "released", "spacecraft": "launched", "game": "released"}[kind]
        return name, f"{name} is a {kind} made by {maker}.", pick([f"It was announced in {rng.randint(2015, 2017)} and {done} on {when}.", f"{done.capitalize()}: {when}."]), [f"It was led by {person()}.", f"It cost {number(10, 900)} million to make."], pick([f"when was {{}} {done}?", f"when did {{}} come out", f"{{}} {'launch' if kind == 'spacecraft' else 'release'} date"]).format(name), f"{name} was {done} on {when}."

    def price():
        name, cost, maker = f"{pick(THINGS)} {pick(['Phone', 'Scooter', 'Car', 'Watch'])} {rng.randint(2, 19)}", pick(["₹", "$", "£"]) + number(90, 990000), pick(THINGS)
        return name, f"The {name} is made by {maker} and has been sold since {rng.randint(2019, 2026)}.", pick([f"Price: {cost}.", f"It starts at {cost}, and the larger one costs more.", f"At launch it was priced at {cost}."]), [f"It comes in {rng.randint(2, 7)} colours.", f"{number(9000, 900000)} were sold in the first month."], pick(["how much does the {} cost?", "{} price", "what is the price of {}"]).format(name), f"The {name} costs {cost}." if "launch" not in name else ""

    def page(title, opening, stated, extra):
        """The same order that web.choose gives: the answer near the start, but not always first."""
        other = [s for s in pick(around)[1][3:9]]
        rest = extra + rng.sample(other, min(len(other), 2))
        rng.shuffle(rest)
        order = [stated, opening, *rest] if rng.random() < .55 else [opening, stated, *rest] if rng.random() < .6 else [opening, rest[0], stated, *rest[1:]]
        return {"title": title, "text": " ".join(order)[:1100]}

    makers = [post, post, boss, won, won, prize, measure, people, day, price]
    while len(out) < count * .62:
        title, opening, stated, extra, ask, answer = pick(makers)()
        out.append(turn(typed(ask, rng), ask.rstrip("?"), page(title, opening, stated, extra), answer))
    while len(out) < count * .72:  # the page doesn't say
        title, opening, stated, extra, ask, answer = pick([post, boss, won, measure, people, day, price])()
        year = re.search(r"\b20\d\d\b", ask)
        if year and rng.random() < .8:  # it is about another year
            ask = ask.replace(year[0], str(int(year[0]) + pick([1, 2])))
        text = " ".join([opening, *(s for s in extra if not s.startswith("By 1961"))])
        if year and year[0] in ask:
            continue
        if year:
            text += " " + stated
        out.append(turn(typed(ask, rng), ask.rstrip("?"), {"title": title, "text": text}, pick([f"I looked it up, but the page I found, {title}, doesn't say.", f"I couldn't find that. The page I read was about {title}."])))
    for title, said in around:  # tell me about ...: the opening, and one thing more
        if len(out) >= count:
            break
        if not re.search(r"\b(is|was|are|were)\b", said[0]) or len(said[0]) + len(said[1]) > 340 or title.split()[0].lower() not in said[0].lower():
            continue
        ask = pick(["tell me about {}", "search for {}", "what do you know about {}?", "look up {} online", "google {}", "give me some information on {}", "explain {}"]).format(title)
        out.append(turn(typed(ask, rng), title, {"title": title, "text": " ".join(said[:7])[:1000]}, f"{said[0]} {said[1]}"))
    rng.shuffle(out)
    return [{"messages": chat} for chat in out]


def main():
    """Writes data/train_all.jsonl: reading, chat and code together, so that none is forgotten."""
    from pathlib import Path

    from data import long_briefs
    from data.coding import lessons as code
    from data.reading import reading, sums
    here, rng = Path(__file__).parent, random.Random(31)
    chat = [json.loads(line) for line in open(here / "train.jsonl", encoding="utf-8")]
    chat = [r for r in chat if len(json.dumps(r)) < 6000]
    parts = {"reading the internet": lessons(1100), "chat": rng.sample(chat, 900), "library": reading(250, seed=91), "sums": sums(120, seed=92), "code": code(620, seed=93), "long code": long_briefs.lessons(170, seed=94)}
    with open(here / "train_all.jsonl", "w", encoding="utf-8") as f:
        for rows in parts.values():
            f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    print({k: len(v) for k, v in parts.items()})


if __name__ == "__main__":
    main()
