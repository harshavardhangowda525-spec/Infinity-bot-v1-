"""Score the bot on questions it never saw in training:

    python evaluate.py          # the trained bot
    python evaluate.py --base   # the original model, for comparison
"""
import argparse
import json
import re
from collections import defaultdict

from data.test_questions import TEST
from data.trades import HELD_OUT
from data.websites import rows as site_rows
from infinity_bot.config import ADAPTER_DIR, TRAIN_FILE
from infinity_bot import plan
from infinity_bot.talk import MAX_TOOL_ROUNDS, parse_tool_call, tool_call_message
from infinity_bot.tools import run_tool

# Fixed tool answers, so results do not depend on the real clock or weather.
CLOCK = {"time": "4:37 PM", "date": "Wednesday, 17 March 2027"}
SKY = {"temperature_c": 13, "condition": "light rain"}
SPECIAL = {"$time": "4:37", "$date": "17 march", "$day": "wednesday", "$temp": "13"}


def fake_tool(name, arguments):
    city = arguments.get("city")
    if name == "get_time":
        return ({"city": city} if city else {}) | CLOCK
    if name == "get_weather":
        return {"city": city} | SKY if city else {"error": "no city given"}
    return run_tool(name, arguments)  # the library and the calculator always give the same answer


def simplify(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def check_no_leaks():
    with open(TRAIN_FILE, encoding="utf-8") as f:
        seen = {simplify(m["content"]) for line in f for m in json.loads(line)["messages"] if m["role"] == "user"}
    leaks = [q for test in TEST for q in test[1] if simplify(q) in seen]
    if leaks:
        raise SystemExit(f"test questions found in training data: {leaks}")


def answer_all(bot, chats, contexts, size=16):
    """Answer the last message of each chat. Returns (calls, text) per chat."""
    calls, texts = [[] for _ in chats], [""] * len(chats)
    todo = list(range(len(chats)))
    for _ in range(MAX_TOOL_ROUNDS + 1):
        waiting = []
        for start in range(0, len(todo), size):
            part = todo[start:start + size]
            for i, text in zip(part, bot.generate([chats[i] for i in part], [contexts[i] for i in part])):
                call = parse_tool_call(text)
                texts[i] = text
                if call:
                    calls[i].append(call)
                    chats[i] += [tool_call_message(*call), {"role": "tool", "content": json.dumps(fake_tool(*call))}]
                    waiting.append(i)
                else:
                    chats[i].append({"role": "assistant", "content": text})
        todo = waiting
    return calls, texts


def passed(tool, city, words, calls, text, group=""):
    if tool == "none":
        if any(group not in ("knowledge", "memory") or call[0] not in ("look_up", "calculate") for call in calls):
            return False
    elif tool != "any":
        if len(calls) != 1 or calls[0][0] != tool:
            return False
        got = str(calls[0][1].get("city") or "").split(",")[0].strip().lower()
        if got != (city or "").lower():
            return False
    text = text.lower().replace("’", "'")
    patterns = [rf"\b{re.escape(w[1:])}\b" if w[0] == "=" else rf"\b{re.escape(SPECIAL.get(w, w))}" for w in words]
    return any(re.search(p, text) for p in patterns)


def score(bot):
    """Run every test question. Returns one row per question."""
    contexts = [t[5] if len(t) > 5 else "" for t in TEST]
    chats, calls, texts = [[] for _ in TEST], [[] for _ in TEST], [""] * len(TEST)
    for turn in range(max(len(t[1]) for t in TEST)):
        active = [i for i, t in enumerate(TEST) if turn < len(t[1])]
        for i in active:
            chats[i].append({"role": "user", "content": TEST[i][1][turn]})
        new_calls, new_texts = answer_all(bot, [chats[i] for i in active], [contexts[i] for i in active])
        for i, c, t in zip(active, new_calls, new_texts):
            calls[i], texts[i] = c, t
    return [{"ok": passed(*t[2:5], c, a, t[0]), "group": t[0], "questions": t[1], "calls": c, "answer": a}
            for t, c, a in zip(TEST, calls, texts)]


def score_sites(bot, count=24):
    """Website plans for kinds of business that are not in the lessons. Returns {what: [right or wrong, ...]}."""
    marks = defaultdict(list)
    for row in site_rows(count, seed=99, kinds=HELD_OUT):
        if row.get("given"):
            continue
        messages = row["messages"]
        brief, want = messages[0]["content"], dict(plan.read(messages[1]["content"]))
        text = bot.generate([messages[:1]], max_new_tokens=420, code=True)[0]
        lines = plan.read(text)
        got = dict(lines)
        marks["complete plan"].append(set(plan.ORDER) <= set(got) and sum(k == "offer" for k, _ in lines) >= 3)
        marks["right name"].append(got.get("name") == want["name"])
        marks["right place"].append(got.get("place") == want["place"])
        marks["right size"].append((got.get("pages") == "Home") == (want["pages"] == "Home"))
        look, wanted = (got.get("look", "") + " - - -").split(), want["look"].split()
        marks["right feeling"].append(look[1] == wanted[1])
        if wanted[2] in brief.lower():
            marks["right colour"].append(look[2] == wanted[2])
        if len(messages) > 2 and messages[2]["role"] == "user":
            change = plan.read(bot.generate([messages[:3]], max_new_tokens=300, code=True)[0])
            marks["changes the right part"].append({k for k, _ in change} == {k for k, _ in plan.read(messages[3]["content"])})
        print("PLAN |", brief.replace("\n", " ")[:150], "|", text.replace("\n", " / ")[:420])
    return marks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", action="store_true")
    parser.add_argument("--adapter", default=str(ADAPTER_DIR))
    parser.add_argument("--small", metavar="FILE", help="score a shrunken model made by deploy/shrink.py")
    parser.add_argument("--save", help="write every answer to this file")
    parser.add_argument("--sites", action="store_true", help="also score website plans")
    args = parser.parse_args()
    check_no_leaks()
    if args.small:
        from infinity_bot.small import SmallBot
        bot = SmallBot(args.small)
    else:
        from infinity_bot.bot import Bot
        bot = Bot(adapter=None if args.base else args.adapter)
    rows = score(bot)
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row["ok"])
        print("PASS" if row["ok"] else "FAIL", "|", " / ".join(row["questions"]), "|", row["calls"], "|",
              row["answer"].replace("\n", " ")[:160])
    print()
    for group, oks in groups.items():
        print(f"{group:10} {sum(oks)}/{len(oks)}")
    print(f"{'TOTAL':10} {sum(r['ok'] for r in rows)}/{len(rows)}")
    if args.sites:
        print()
        for what, oks in score_sites(bot).items():
            print(f"{what:24} {sum(oks)}/{len(oks)}")
    if args.save:
        with open(args.save, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
