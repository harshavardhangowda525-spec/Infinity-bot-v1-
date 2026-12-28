"""Everyday questions with answers written by people, from two open collections:
Databricks Dolly 15k (CC BY-SA 3.0) and OpenAssistant OASST2 (Apache 2.0).  python -m data.open_talk <folder with both files>

Left out: anything that goes out of date, plain facts (Infi looks those up), and answers that are poor, risky or about other assistants."""
import gzip
import json
import random
import re
import sys
from pathlib import Path

from data.test_questions import TEST
from infinity_bot import web

DATED = re.compile(r"\b(20[12]\d|current(ly)?|latest|newest|recent(ly)?|nowadays|today|now|this year|so far|as of|president|prime minister|ceo|net worth|richest|stock|bitcoin|crypto\w*|covid\w*|twitter|elon|trump|biden|putin|ukraine|chatgpt|gpt\S*|bard|llama|alpaca)\b", re.I)
OTHERS = re.compile(r"open.?assistant|laion|language model|\bas an? (ai|assistant)|databricks|\bdolly\b|\bspark\b|i am an ai|i'm an ai|artificial intelligence|\bprompt\b|wikipedia|https?:|\[\d+\]", re.I)
RISKY = re.compile(r"\b(sex\w*|porn\w*|nude|erotic|suicid\w*|self.harm|kill\w*|murder\w*|rape\w*|gun|guns|weapon\w*|bomb\w*|drug|drugs|cocaine|heroin|meth|weed|cannabis|marijuana|hack\w*|stalk\w*|nazi\w*|hitler|racis\w*|slur|terroris\w*|abortion|trans\w* (people|wom[ae]n|m[ae]n)|religio\w*|islam\w*|muslim\w*|jew\w*|christian\w*|israel\w*|palestin\w*|dosage?|mg|overdose|fuck\w*|shit|bitch|idiot|stupid|gambl\w*|bet|betting|escort|steal\w*|illegal\w*|torrent\w*|pirat\w*)\b", re.I)
POOR = re.compile(r"(.)\1{4,}|\?\s*$|^(yes|no)\W*$|i (don.?t|do not) know|sorry|cannot|can't help|\bidk\b|```|\t|\|.*\|", re.I | re.S)


def tidy(text):
    text = re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()
    text = re.sub(r"\*\*|__|^#+ ", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", re.sub(r"^\s*[*•] ?", "- ", text, flags=re.M))
    return text[:1].upper() + text[1:]


def good(question, answer, most=120):
    words = len(answer.split())
    if not 3 <= len(question.split()) <= 45 or not 18 <= words <= most or "\n\n\n" in question:
        return False
    if DATED.search(question + " " + answer) or OTHERS.search(question + " " + answer) or RISKY.search(question + " " + answer) or POOR.search(answer):
        return False
    if answer[-1] not in ".!)”\"" and not re.search(r"\n(- |\d+[.)])", answer):  # stopped in the middle
        return False
    letters = [c for c in question + answer if c.isalpha()]
    if sum(c.isascii() for c in letters) < .97 * len(letters) or sum(c.isupper() for c in letters) > .15 * len(letters):
        return False
    try:
        return not web.wants(question)  # facts and news are looked up
    except Exception:
        return False


def collect(folder):
    out, seen = [], {re.sub(r"\W+", " ", q.lower()).strip() for t in TEST for q in t[1]}
    with open(folder / "dolly.jsonl", encoding="utf-8") as f:
        for row in map(json.loads, f):
            if not row["context"] and row["category"] in ("general_qa", "brainstorming", "creative_writing", "open_qa"):
                out.append((row["category"], [row["instruction"], row["response"]]))
    with gzip.open(folder / "oasst2.gz", "rt", encoding="utf-8") as f:
        for tree in map(json.loads, f):
            at, talk = tree["prompt"], []
            while at:
                labels = at.get("labels") or {}
                if at["lang"] != "en" or at.get("deleted") or (labels.get("quality") or {}).get("value", 1) < .6 and at["role"] == "assistant":
                    break
                talk.append(at["text"])
                at = min(at["replies"], key=lambda r: 9 if r.get("rank") is None else r["rank"]) if at["replies"] else None
            talk = talk[:len(talk) // 2 * 2][:4]
            if talk:
                out.append(("oasst", talk))
    kept = []
    for kind, talk in out:
        talk = [tidy(t) for t in talk]
        key = re.sub(r"\W+", " ", talk[0].lower()).strip()
        while talk and not all(good(q, a) for q, a in zip(talk[::2], talk[1::2])):
            talk = talk[:-2]
        if talk and key not in seen:
            seen.add(key)
            kept.append((kind, talk))
    return kept


def lessons(folder, count, seed=71):
    rng = random.Random(seed)
    some = collect(Path(folder))
    share = {"general_qa": .3, "brainstorming": .22, "creative_writing": .08, "open_qa": .12, "oasst": .28}
    out = []
    for kind, part in share.items():
        group = [t for k, t in some if k == kind]
        out += rng.sample(group, min(len(group), round(count * part)))
    return [{"messages": [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(talk)]} for talk in out]


if __name__ == "__main__":
    import collections
    kept = collect(Path(sys.argv[1]))
    print(len(kept), collections.Counter(k for k, _ in kept))
    for kind, talk in random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 4).sample(kept, 14):
        print("--", kind, "|", " >> ".join(t.replace("\n", " / ")[:260] for t in talk))
