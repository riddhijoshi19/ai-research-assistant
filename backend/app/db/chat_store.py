"""Small, single-workspace history stored beside the document indexes."""
from contextlib import contextmanager, closing
import json
import sqlite3

from app.db.graph_store import data_dir

HISTORY_LIMIT = 50


@contextmanager
def connection():
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / "chat.sqlite3", timeout=10)) as db, db:
        db.execute("PRAGMA secure_delete=ON")
        db.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, entry TEXT NOT NULL)")
        yield db


def history():
    with connection() as db:
        return [json.loads(raw) for (raw,) in db.execute("SELECT entry FROM history ORDER BY id")]


def save(entry):
    with connection() as db:
        db.execute("INSERT INTO history(entry) VALUES (?)", (json.dumps(entry),))
        db.execute(
            "DELETE FROM history WHERE id NOT IN (SELECT id FROM history ORDER BY id DESC LIMIT ?)",
            (HISTORY_LIMIT,),
        )


def clear():
    with connection() as db:
        db.execute("DELETE FROM history")


def forget_document(doc_id):
    with connection() as db:
        ids = [
            i for i, raw in db.execute("SELECT id, entry FROM history")
            if any(c["document_id"] == doc_id for c in json.loads(raw)["data"]["retrieved_chunks"])
        ]
        db.executemany("DELETE FROM history WHERE id=?", ((i,) for i in ids))
