"""SQLite store for local single-machine use. All lookups include the cookie owner."""

import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

import config

SCHEMA = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
DEFAULT = "sales_data.csv"
SAMPLES = {f.name: f for f in config.SAMPLE_DIR.glob("*.csv")}


@contextmanager
def session(owner):
    config.DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(config.DATABASE_PATH, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        with db:
            now = int(time.time())
            db.execute("DELETE FROM workspaces WHERE updated < ?", (now - 86400,))
            db.execute(
                "INSERT INTO workspaces VALUES(?,?,?) ON CONFLICT(owner) DO UPDATE SET updated=excluded.updated",
                (owner, DEFAULT, now),
            )
            yield Workspace(db, owner)
    finally:
        db.close()


class Workspace:
    def __init__(self, db, owner):
        self.db = db
        self.owner = owner

    def sql(self, statement, *params):
        return self.db.execute(statement, (self.owner, *params))

    def active(self):
        return self.sql("SELECT active FROM workspaces WHERE owner=?").fetchone()[0]

    def files(self):
        result = [{"id": key, "name": key} for key in SAMPLES]
        return result + [
            dict(row)
            for row in self.sql("SELECT id,name FROM datasets WHERE owner=? ORDER BY rowid")
        ]

    def select(self, key):
        if not any(f["id"] == key for f in self.files()):
            raise LookupError("Dataset not found")
        self.db.execute("UPDATE workspaces SET active=? WHERE owner=?", (key, self.owner))

    def add(self, key, name, data):
        if len(self.files()) >= len(SAMPLES) + 5:
            raise ValueError("Five uploads per workspace. Reset to start again.")
        self.sql("INSERT INTO datasets VALUES(?,?,?,?)", key, name, data)
        self.select(key)

    def dataset(self):
        key = self.active()
        if key in SAMPLES:
            return key, key, SAMPLES[key].read_bytes()
        row = self.sql("SELECT name,content FROM datasets WHERE owner=? AND id=?", key).fetchone()
        if row is None:
            raise LookupError("Dataset not found")
        return key, row["name"], row["content"]

    def save(self, key, file_id, name, query, status, pdf):
        if self.active() != file_id:
            raise LookupError("Dataset changed. Run again.")
        self.sql(
            "INSERT INTO runs(owner,id,dataset,name,query,status,pdf) VALUES(?,?,?,?,?,?,?)",
            key,
            file_id,
            name,
            query,
            status,
            pdf,
        )
        self.sql(
            "DELETE FROM runs WHERE owner=? AND rowid NOT IN (SELECT rowid FROM runs WHERE owner=? ORDER BY rowid DESC LIMIT 15)",
            self.owner,
        )

    def history(self):
        return [
            dict(row)
            for row in self.sql(
                "SELECT id, name AS file_name, query, status, created AS created_at FROM runs WHERE owner=? ORDER BY rowid DESC"
            )
        ]

    def report(self, run_id):
        if run_id:
            row = self.sql("SELECT pdf FROM runs WHERE owner=? AND id=?", run_id).fetchone()
        else:
            row = self.sql(
                "SELECT pdf FROM runs WHERE owner=? AND dataset=? ORDER BY rowid DESC LIMIT 1",
                self.active(),
            ).fetchone()
        if row is None:
            raise LookupError("Report unavailable")
        return row[0]
