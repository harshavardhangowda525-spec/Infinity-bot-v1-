"""Checks the website-code lessons and what happens to the code Infi writes."""
import random
import re
import unittest

from data import changes
from data.coding import a_change, homepage, inner, lessons
from data.trades import HELD_OUT, KINDS
from data.websites import a_brief
from infinity_bot.edits import apply, changed_lines, finish, finish_main, one_by_one, only_add, titles
from infinity_bot.talk import OPENING, Talker


class Says(Talker):
    def __init__(self, text):
        self.text = text

    def _pieces(self, *args, **options):
        begun = args[6] if self.text.startswith(args[6]) else ""
        yield from re.findall(r".{1,9}", self.text[len(begun):], re.S)


class CodeTests(unittest.TestCase):
    def setUp(self):
        rng = random.Random(4)
        self.sites = [homepage(a_brief(rng, [k for k in KINDS if k not in HELD_OUT])[1], n) for n in range(60)]

    def test_lessons_are_whole_pages_that_differ(self):
        for p, code in self.sites:
            self.assertEqual(finish(code), code)
            for tag in ("section", "div", "main", "svg", "style"):
                self.assertEqual(len(re.findall(rf"<{tag}[ >]", code)), code.count(f"</{tag}>"), tag)
            self.assertEqual(list(titles(code).values()), p.pages[1:])
            self.assertNotIn("http", code)
        self.assertGreater(len({c.split("<main>")[1] for _, c in self.sites}), 55)

    def test_changes_fit_the_code(self):
        rng = random.Random(2)
        for p, code in self.sites:
            _, new = a_change(rng, p, code)
            if new != code:
                self.assertEqual(apply(code, changed_lines(code, new)), new)
        self.assertIsNone(apply(code, "- not there\n+ new"))
        self.assertIsNone(apply(code, "I can't"))

    def test_cut_short_code_is_closed_or_refused(self):
        code = self.sites[0][1]
        self.assertTrue(finish(code[:-200]).endswith("</html>"))
        self.assertEqual(finish(code[:300]), "")
        self.assertEqual(finish_main("sorry"), "")

    def test_writing_a_page_another_page_and_a_change(self):
        p, code = self.sites[0]
        self.assertEqual(list(Says(code).write("A shop"))[-1], ("code", code))
        main = inner(p, "Contact", 1)
        self.assertEqual(list(Says(main).write("A shop", code, page="Contact"))[-1], ("code", main))
        line = next(x for x in code.split("\n") if x.startswith("--hot"))
        self.assertIn("--hot:#123456;", list(Says(f"- {line}\n+ --hot:#123456;").write("A shop", code, change="blue"))[-1][1])
        self.assertEqual(list(Says("- nothing\n+ x").write("A shop", code, change="blue"))[-1][0], "say")

    def test_tested_kinds_are_not_in_the_lessons(self):
        text = "\n".join(l["messages"][0]["content"].lower() for l in lessons(200))
        for kind in HELD_OUT:
            self.assertNotIn(kind, text)


class LongTests(unittest.TestCase):
    def test_the_look_is_said_before_the_colours(self):
        for row in lessons(60, seed=8):
            talk = row["messages"]
            said, hot = re.search(r"/\* (\w+), (\w+), \w+ \*/\n.*?\n:root\{\n--bg:(#\w+)", talk[1]["content"], re.S).group(2, 3)
            self.assertEqual(said == "dark", int(hot[1:3], 16) < 128)
            self.assertIn('role="img" aria-label="', talk[1]["content"])

    def test_carries_on_when_time_is_up(self):
        page = OPENING + "Farm</title>\n<style>\na{}\n</style>\n<body>\n<main>\n<p>Hi</p>\n</main>\n</body>\n</html>"

        class Slow(Talker):
            def _pieces(self, *args, **options):
                yield from page[len(args[6]):]
        begun, goes = "", 0
        while goes < 200:
            goes += 1
            events = list(Slow().write("A gym", begun=begun, until=0.001))
            begun += "".join(text for kind, text in events if kind == "text")
            if events[-1][0] == "code":
                break
            self.assertEqual(events[-1][0], "more")
        self.assertEqual(events[-1], ("code", page))
        self.assertGreater(goes, 50)

    def test_the_colour_is_the_one_it_names(self):
        page = OPENING + "A</title>\n<style>\n/* green, light, calm */\n:root{\n--bg:#f1f5fd;\n--ink:#111622;\n--hot:#3d79fa;\n--on:#ffffff;\n--card:#cedbf6;\n}\na{}\n</style>\n<body>\n<main>\n<p>Hi</p>\n</main>\n</body>\n</html>"

        class Letters(Talker):
            def __init__(self, page):
                self.page = page

            def _pieces(self, *args, **options):
                yield from self.page[len(args[6]):]
        events = list(Letters(page).write("A farm, use green"))
        code = events[-1][1]
        self.assertEqual("".join(text for kind, text in events if kind == "text"), code)
        r, g, b = (int(code.split("--hot:#")[1][i:i + 2], 16) for i in (0, 2, 4))
        self.assertTrue(g > r and g > b)
        self.assertEqual(code.split("a{}")[1], page.split("a{}")[1])
        self.assertEqual(list(Letters(code).write("A farm, use green"))[-1][1], code)

    def test_the_movement_suits_the_business(self):
        from data.drawings import ART, MOVES
        for kind in ("cafe", "gym", "hotel"):
            right = [m for m in MOVES if f'class="{m}"' in "\n".join(ART[kind])]
            wrong = "spin" if "spin" not in right else "beat"
            for wrote in ([wrong], [], right):
                page = (OPENING + "A</title>\n<style>\na{}\n" + "".join(MOVES[m][0] + "\n" for m in wrote) + "b{}\n" + "".join(MOVES[m][1] + "\n" for m in wrote)
                        + "</style>\n<body>\n<main>\n<p>Hi</p>\n</main>\n</body>\n</html>")

                class Model(Talker):
                    def _pieces(self, *args, **options):
                        if args[6].endswith('aria-label="'):
                            yield from kind + '" viewBox'
                            return
                        done = args[6].rstrip("\n").split("\n")[-1]  # carries on after the last line it finds
                        rest = page[len(args[6]):] if page.startswith(args[6]) else page.split("\nb{}\n")[1] if done == "b{}" or done.startswith("@") else "b{}\n" + page.split("\nb{}\n")[1] if done != "</style>" else page.split("</style>\n")[1]
                        if done.startswith("@") and not page.startswith(args[6]):
                            rest = page[page.index("</style>"):]
                        yield from re.findall(r".{1,7}", rest, re.S)
                code = list(Model().write("A " + kind))[-1][1]
                head = code.split("</style>")[0]
                for m in MOVES:
                    self.assertEqual((MOVES[m][0] in head, MOVES[m][1] in head), (m in right,) * 2, (kind, wrote, m))
                self.assertEqual(code.count("</style>"), 1)
                self.assertTrue(code.endswith("<p>Hi</p>\n</main>\n</body>\n</html>"))

    def test_nothing_stray_after_a_drawing(self):
        top = OPENING + "A</title>\n<style>\na{}\n</style>\n<body>\n<main>\n<svg>\n<path/>\n</svg>"
        rest = "\n<h1>Hi</h1>\n</main>\n</body>\n</html>"

        class Model(Talker):
            def _pieces(self, *args, **options):
                begun = args[6]
                text = (top + rest)[len(begun):] if begun.endswith("</svg>\n") else (top + "bite mark" + rest)[len(begun):]
                yield from re.findall(rf".{{1,{size}}}", text, re.S)
        for size in range(1, 30):
            events = list(Model().write("A shop"))
            self.assertEqual(events[-1], ("code", top + rest), size)
            self.assertEqual("".join(x for k, x in events if k == "text"), top + rest)

    def test_a_homepage_keeps_its_opening_scene(self):
        head = OPENING + "A</title>\n<style>\nnav b{font:400 28px/1 Gloock}\n"
        good, end = "h1 em{color:var(--hot)}\n.hero{padding:4vh}\n.list{x:y}\n", "</style>\n<body>\n<main>\n<h1>Hi</h1>\n</main>\n</body>\n</html>"

        class Model(Talker):
            def _pieces(self, *args, **options):
                begun = args[6]
                strayed = head + "h1{font-size:9px}\nh2{a:b}\n" + end
                whole = head + good + end
                text = whole[len(begun):] if whole.startswith(begun) and len(begun) > len(head) else strayed[len(begun):]
                yield from re.findall(rf".{{1,{size}}}", text, re.S)
        for size in (1, 3, 7, 12):
            events = list(Model().write("A shop"))
            self.assertEqual(events[-1], ("code", head + good + end), size)
            self.assertEqual("".join(x for k, x in events if k == "text"), head + good + end)

    def test_change_lessons_change_only_what_was_asked(self):
        for row in changes.lessons(60, seed=5):
            code, lines = row["messages"][1]["content"], row["messages"][3]["content"]
            new = apply(code, lines)
            self.assertEqual(finish(new), new)
            self.assertEqual(apply(code, changed_lines(code, new)), new)

    def test_something_new_goes_in_the_right_place(self):
        old = "<p>a</p>\n</div>\n<p>b</p>\n</div>\n<p>c</p>"
        new = "<p>a</p>\n</div>\n<p>b</p>\n</div>\n<p>new</p>\n<p>c</p>"
        self.assertEqual(apply(old, changed_lines(old, new)), new)

    def test_several_changes_are_told_apart(self):
        for message, parts in [
            ("make it gold and remove the drawing", ["make it gold", "remove the drawing"]),
            ("1. bigger headline\n2. round buttons", ["bigger headline", "round buttons"]),
            ("Use blue. Also make the headline smaller", ["Use blue", "make the headline smaller"]),
            ("we don't do massage any more, remove it", ["we don't do massage any more, remove it"]),
            ("for cleaning, write 'Quick, gentle and calm'", ["for cleaning, write 'Quick, gentle and calm'"]),
            ("change the headline to “Make it, use it and love it”", ["change the headline to “Make it, use it and love it”"]),
            ("add a section Good to know: Children are welcome, and so are dogs", ["add a section Good to know: Children are welcome, and so are dogs"]),
        ]:
            self.assertEqual(one_by_one(message), parts)

    def test_several_changes_are_made_one_at_a_time(self):
        code = homepage(a_brief(random.Random(4), list(KINDS))[1], 4)[1]
        size = re.search(r"--ink:#\w+;", code)[0]

        class Model(Talker):
            asked = []

            def _pieces(self, messages, context, sample, stop, max_new_tokens=400, code=False, begun=""):
                self.asked.append(messages[-1]["content"])
                if "ink" in self.asked[-1]:
                    whole = f"- {size}\n+ --ink:#123456;"
                elif "line" in self.asked[-1]:
                    whole = "- </main>\n+ <p>new</p>\n+ </main>"
                else:
                    whole = "- not there\n+ x"
                for letter in whole[len(begun):]:
                    yield letter

        bot, ask = Model(), "change the ink and add a line. Also remove the ghost"
        events = list(bot.write("brief", code, change=ask))
        self.assertEqual(bot.asked, ["change the ink", "add a line", "remove the ghost", "remove the ghost"])
        self.assertIn(("missed", "remove the ghost"), events)
        new = events[-1][1]
        self.assertEqual(events[-1][0], "code")
        self.assertEqual(new, code.replace(size, "--ink:#123456;").replace("</main>", "<p>new</p>\n</main>"))
        text, bot.asked = "".join(v for k, v in events if k == "text"), []
        for cut in range(0, len(text), 7):  # stopped anywhere, it carries on to the same page
            self.assertEqual(list(bot.write("brief", code, change=ask, begun=text[:cut]))[-1], ("code", new), cut)

    def test_adding_leaves_what_is_there(self):
        from data.changes import a_request
        old, new = "<div><p>Lakshmi from Domlur</p><span>Nobody made me feel bad about it.</span></div>", "<div><p>Priya</p><span>The kindest dentist.</span></div>"
        change = f"- {old}\n+ {new}"
        self.assertEqual(only_add('add a review from Priya: "The kindest dentist."', change), f"- {old}\n+ {old}\n+ {new}")
        for ask in ('replace the review with one from Priya: "The kindest dentist."', "change the headline", "remove the review section"):
            self.assertEqual(only_add(ask, change), change)
        for seed in range(150):  # the right answers in the lessons stay as they are
            rng = random.Random(seed)
            plan, code = homepage(a_brief(rng, list(KINDS))[1], seed)
            ask, want = a_request(rng, plan, code, 1)
            right = changed_lines(code, want)
            self.assertEqual(apply(code, only_add(ask, right)), want, ask)

    def test_long_messages(self):
        from data.long_briefs import lessons as long_lessons
        some = long_lessons(40, seed=3)
        sizes = [len(row["messages"][0]["content"].split()) for row in some]
        self.assertGreater(min(sizes), 90)
        self.assertGreater(max(sizes), 700)
        for row in some:
            brief, code = row["messages"][0]["content"], row["messages"][1]["content"]
            self.assertLess(len(brief), 8000)
            self.assertEqual(finish(code), code)
            for number in re.findall(r"<p>(\+?[\d ]{10,})</p>", code):
                self.assertIn(number, brief)


if __name__ == "__main__":
    unittest.main()
