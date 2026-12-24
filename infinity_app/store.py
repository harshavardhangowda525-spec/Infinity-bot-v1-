"""Everything the app remembers, in one SQLite database."""
import json
import sqlite3
import threading
import time


class Store:
    """Small documents grouped by kind: chat, project, lesson, memory, setting."""

    def __init__(self, path):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS docs (id INTEGER PRIMARY KEY, "
                        "kind TEXT NOT NULL, changed REAL NOT NULL, data TEXT NOT NULL)")
        self.db.commit()

    def all(self, kind, newest_first=False):
        order = "changed DESC, id DESC" if newest_first else "id"
        with self.lock:
            rows = self.db.execute(f"SELECT id, data FROM docs WHERE kind = ? ORDER BY {order}", (kind,)).fetchall()
        return [{**json.loads(data), "id": key} for key, data in rows]

    def get(self, kind, key):
        with self.lock:
            row = self.db.execute("SELECT data FROM docs WHERE kind = ? AND id = ?", (kind, key)).fetchone()
        return {**json.loads(row[0]), "id": key} if row else None

    def add(self, kind, data):
        with self.lock:
            last = self.db.execute("SELECT MAX(id) FROM docs").fetchone()[0] or 0
            key = max(last + 1, int(time.time() * 1000))  # never used again, even after a delete
            self.db.execute("INSERT INTO docs VALUES (?, ?, ?, ?)", (key, kind, time.time(), json.dumps(data)))
            self.db.commit()
        return key

    def load(self, rows):
        with self.lock:
            self.db.executemany("INSERT INTO docs VALUES (?, ?, ?, ?)",
                                [(int(r["id"]), str(r["kind"]), float(r["changed"]), json.dumps(dict(r["data"]))) for r in rows])

    def dump(self):
        with self.lock:
            rows = self.db.execute("SELECT id, kind, changed, data FROM docs").fetchall()
        return [{"id": key, "kind": kind, "changed": changed, "data": json.loads(data)} for key, kind, changed, data in rows]

    def update(self, kind, key, **changes):
        """Change some fields. Returns False if the document is gone."""
        with self.lock:
            row = self.db.execute("SELECT data FROM docs WHERE kind = ? AND id = ?", (kind, key)).fetchone()
            if not row:
                return False
            self.db.execute("UPDATE docs SET changed = ?, data = ? WHERE id = ?",
                            (time.time(), json.dumps({**json.loads(row[0]), **changes}), key))
            self.db.commit()
        return True

    def delete(self, kind, key):
        with self.lock:
            self.db.execute("DELETE FROM docs WHERE kind = ? AND id = ?", (kind, key))
            self.db.commit()

    def settings(self):
        rows = self.all("setting")
        return rows[0] if rows else {}

    def set(self, **changes):
        rows = self.all("setting")
        if rows:
            self.update("setting", rows[0]["id"], **changes)
        else:
            self.add("setting", changes)
