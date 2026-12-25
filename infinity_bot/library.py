"""An offline library: every article of Simple English Wikipedia, searchable without the internet.

    python -m infinity_bot.library wiki.parquet library.db     # build it once

Text: Wikipedia contributors, CC BY-SA 4.0.
"""
import math
import os
import re
import sqlite3
import sys
import zlib

from .config import ROOT

SOURCE = "https://huggingface.co/datasets/wikimedia/wikipedia/resolve/main/20231101.simple/train-00000-of-00001.parquet"
KEEP = 6000       # characters of each article
ANSWER = 600      # characters the model gets to read
ENDS = re.compile(r"\n\s*(References|Related pages|Other websites|Notes|Sources|Further reading|Gallery|See also)\s*\n")
WORDS = re.compile(r"[^\W_]+")
SMALL = set("""a an the of in on at to for by from with and or is are was were be been do does did has have had what who whom whose which when where why
how many much long old tall big far tell me about explain describe define meaning mean definition give information info it its this that there their his her
i you we they can could would will please know some any called name named year first last wikipedia""".split())

# Words that say what is asked about something, not what it is: "who invented the telephone" is about the telephone.
ASKS = set("""invented invent inventor discovered discover discoverer wrote write written writer author painted paint painter built build made make created creator founded founder
population capital currency language first last tallest biggest largest highest longest smallest end ended start started begin began happen happened born die died age height weight size
cause causes caused kind type animal country city located live lives president king queen leader won win winner work works""".split())


def build(parquet, out):
    import pyarrow.parquet as pq
    db = sqlite3.connect(out)
    db.executescript("""PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
        CREATE TABLE page (id INTEGER PRIMARY KEY, title TEXT, plain TEXT, size INTEGER, body BLOB);
        CREATE VIRTUAL TABLE words USING fts5(title, body, content='', tokenize='porter unicode61 remove_diacritics 2');""")
    n = 0
    for batch in pq.ParquetFile(parquet).iter_batches(5000, columns=["title", "text"]):
        for title, text in zip(*[c.to_pylist() for c in batch.columns]):
            body = ENDS.split(text)[0].strip()
            if len(body) < 60 or title.startswith(("List of", "Category:")):
                continue
            n += 1
            short = body[:KEEP]
            db.execute("INSERT INTO page VALUES (?,?,?,?,?)", (n, title, plain(title), len(text), zlib.compress(short.encode(), 9)))
            db.execute("INSERT INTO words (rowid, title, body) VALUES (?,?,?)", (n, title, short[:2500]))
    db.executescript("CREATE INDEX by_title ON page (plain); INSERT INTO words(words) VALUES('optimize');")
    db.commit()
    db.execute("VACUUM")
    print(f"{n:,} articles, {os.path.getsize(out) / 1e6:.0f} MB")


def plain(text):
    return " ".join(WORDS.findall(text.lower()))


def sentences(text):
    return [s.strip() for line in text.split("\n") for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"])", line) if s.strip()]


def stem(word):
    return re.sub(r"(ing|ed|es|s|e)$", "", word) if len(word) > 4 else word


class Library:
    def __init__(self, path=None):
        self.path = path or os.environ.get("LIBRARY_FILE") or ROOT / "library.db"

    def ready(self):
        return os.path.exists(self.path)

    def open(self):
        return sqlite3.connect(f"file:{self.path}?mode=ro&immutable=1", uri=True)

    def find(self, query):
        """The best article for some words, as {"title", "text"}, or None."""
        said = plain(query)
        words = [w for w in said.split() if w not in SMALL] or said.split()
        if not words or not self.ready():
            return None
        db = self.open()
        try:
            core = " ".join(words)
            seen = {}
            # An article named exactly like (part of) the question is almost always the right one.
            names = {said, core} | {" ".join(words[i:j]) for i in range(len(words)) for j in range(i + 1, len(words) + 1)}
            full = said.split()[:16]
            names |= {" ".join(full[i:j]) for i in range(len(full)) for j in range(i + 2, len(full) + 1)}  # "president of india"
            names |= {n[:-1] for n in names if n.endswith("s") and len(n) > 4}
            marks = ",".join("?" * len(names))
            subject = [w for w in words if w not in ASKS] or words
            for key, name, size in db.execute(f"SELECT id, plain, size FROM page WHERE plain IN ({marks})", list(names)):
                if len(words) > 1 and set(name.split()) <= ASKS:
                    continue
                has = set(name.split()) & set(words)
                if not has:
                    continue
                share = 1 if name in (said, core) else len(has & set(subject)) / len(subject)
                seen[key] = 9 * share + 2 * len(has) + math.log10(size) * 1.5
            for joined in (" ", " OR "):
                match = joined.join(f'"{w}"' for w in words)
                rows = db.execute("SELECT rowid, bm25(words, 8.0, 1.0) FROM words WHERE words MATCH ? ORDER BY 2 LIMIT 30", (match,)).fetchall()
                for key, rank in rows:
                    size, name = db.execute("SELECT size, plain FROM page WHERE id = ?", (key,)).fetchone()
                    value = min(10, -rank) * .6 + math.log10(size) * 1.5 + (2 if joined == " " else 0)
                    value -= .4 * len(set(name.split()) - set(words))
                    seen[key] = max(seen.get(key, 0), value) + (1 if key in seen else 0)
                if len(rows) >= 5:
                    break
            if not seen:
                return None
            best = max(seen, key=seen.get)
            title, body = db.execute("SELECT title, body FROM page WHERE id = ?", (best,)).fetchone()
        finally:
            db.close()
        return {"title": title, "text": self.passage(zlib.decompress(body).decode(), title, words)}

    @staticmethod
    def passage(body, title, words):
        """The opening, then the sentences that share most words with the question, in their own order."""
        parts = sentences(body)
        about = {stem(w) for w in words} - {stem(w) for w in plain(title).split()}
        value = {i: len(about & {stem(w) for w in plain(s).split()}) for i, s in enumerate(parts)}
        chosen, room = [], ANSWER
        for i in [0, *sorted(range(1, len(parts)), key=lambda i: (-value[i], i))]:
            if len(parts[i]) + 1 > room and chosen:
                continue
            chosen.append(i)
            room -= len(parts[i]) + 1
            if room < 60 or len(chosen) >= 6:
                break
        return " ".join(parts[i] for i in sorted(chosen))[:ANSWER + 300]


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
