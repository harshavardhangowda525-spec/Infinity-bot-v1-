"""Writes data/train_top.jsonl, a short extra round: drawings, several changes in one message, and a share of everything else.
python -m data.round8, after data.round7"""
import json
import random
from pathlib import Path

from data import changes
from data.drawing_practice import practice


def main():
    here, rng = Path(__file__).parent, random.Random(80)
    with open(here / "train_next.jsonl", encoding="utf-8") as f:
        old = [json.loads(line) for line in f]
    talk = [r for r in old if not r.get("code")]
    several = [r for r in changes.lessons(500, seed=92) if len(r["messages"][3]["content"]) > 250][:150]
    rows = practice(6, seed=81) + several + rng.sample(talk, 200)
    with open(here / "train_top.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    print(len(rows), "lessons")


if __name__ == "__main__":
    main()
