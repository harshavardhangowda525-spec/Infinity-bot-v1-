"""Writes data/train_draw.jsonl: whole homepages up to the drawing, to practise only the drawing, and some lessons of all other kinds."""
import json
import random
from pathlib import Path

from data.coding import homepage
from data.trades import HELD_OUT, KINDS
from data.websites import a_brief


def practice(each, seed=61):
    rng, out = random.Random(seed), []
    for kind in KINDS:
        if kind in HELD_OUT:
            continue
        for _ in range(each):
            text, plan = a_brief(rng, [kind])
            code = homepage(plan, rng.randrange(10 ** 9))[1]
            start, end = code.index("<svg"), code.index("</svg>") + len("</svg>")
            out.append({"messages": [{"role": "user", "content": text}, {"role": "assistant", "content": code[:end]}], "code": True, "part": code[start:end]})
    return out


def main():
    here, rng = Path(__file__).parent, random.Random(62)
    with open(here / "train_all.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]
    rows = [r for r in rows if len(json.dumps(r)) < 14000]  # short ones: quick to go over again
    some = rng.sample([r for r in rows if r.get("code")], 110) + rng.sample([r for r in rows if not r.get("code")], 190)
    new = practice(16)
    with open(here / "train_draw.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in new + some)
    print(len(new), "drawings,", len(some), "others")


if __name__ == "__main__":
    main()
