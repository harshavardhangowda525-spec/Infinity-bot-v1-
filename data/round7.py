"""Writes data/train_next.jsonl, the lessons for the next Infi: exact changes, wider talk, long messages, and some of everything it knows.
python -m data.round7 <folder with the open question sets> [big]
With "big" it writes data/train_big.jsonl: several times as much, for a bigger model on a graphics card."""
import json
import random
import re
import sys
from pathlib import Path

from data import changes, everyday, long_briefs, open_talk
from data.drawing_practice import practice
from data.test_questions import TEST
from data.wide_questions import WIDE


def simple(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def main():
    here, rng = Path(__file__).parent, random.Random(70)
    with open(here / "train_all.jsonl", encoding="utf-8") as f:
        old = [json.loads(line) for line in f]
    talk = [r for r in old if not r.get("code")]
    pages = [r for r in old if r.get("code") and len(json.dumps(r)) < 13000]
    big = sys.argv[2:] == ["big"]
    many = lambda small, large: large if big else small
    parts = {
        "changes": changes.lessons(many(620, 3000)),
        "open talk": open_talk.lessons(sys.argv[1], many(1500, 6000)),
        "everyday": everyday.lessons(),
        "tools and facts": talk if big else rng.sample(talk, 620),
        "long messages": [r for r in long_briefs.lessons(many(220, 2400), seed=93) if len(r["messages"][0]["content"].split()) > 350][:many(60, 700)],
        "pages": pages if big else rng.sample(pages, 60),
        "drawings": practice(many(1, 10), seed=64),
    }
    exam = {simple(q) for t in TEST for q in t[1]} | {simple(q) for _, q, _ in WIDE}
    rows = []
    for name, some in parts.items():
        kept = [r for r in some if not any(m["role"] == "user" and simple(m["content"]) in exam for m in r["messages"])] if name in ("open talk", "everyday") else some
        print(f"{name}: {len(kept)}")
        rows += kept
    with open(here / ("train_big.jsonl" if big else "train_next.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    print(len(rows), "lessons")


if __name__ == "__main__":
    main()
