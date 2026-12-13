"""Persistent relationship index; source IDs refer to original Chroma chunks."""
from collections import deque
from contextlib import closing
import os
from pathlib import Path
import re
import sqlite3


def data_dir():
    return Path(os.getenv("RESEARCH_DATA_DIR", "app/storage"))


def canonical(name):
    return " ".join(re.findall(r"\w+", name.casefold()))


def contains_entity(text, name):
    return bool(name and f" {name} " in f" {canonical(text)} ")


class GraphStore:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "graph.sqlite3"

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.path, timeout=10)

    def add(self, edges):
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS edge (
                    subject TEXT, relation TEXT, object TEXT, source TEXT,
                    PRIMARY KEY (subject, relation, object, source)
                );
                CREATE INDEX IF NOT EXISTS edge_object ON edge(object);
            """)
            db.executemany("INSERT OR IGNORE INTO edge VALUES (?, ?, ?, ?)", edges)

    def remove_document(self, document_id):
        if not self.path.is_file():
            return
        prefix = f"{document_id}_"
        with closing(self.connect()) as db, db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='edge'").fetchone():
                db.execute("DELETE FROM edge WHERE substr(source, 1, ?) = ?", (len(prefix), prefix))

    def expand(self, query, limit=10, hops=2):
        if not self.path.is_file():
            return []
        with closing(self.connect()) as db:
            # Explicit question mentions seed traversal; no match safely falls back to vector search.
            names = db.execute("SELECT subject FROM edge UNION SELECT object FROM edge")
            seeds = sorted(
                (row[0] for row in names if contains_entity(query, row[0])),
                key=lambda name: (-len(name.split()), name),
            )[:8]
            queue = deque((name, 0) for name in seeds)
            visited = set(seeds)
            seen_sources = set()
            results = []
            while queue and len(results) < limit:
                name, depth = queue.popleft()
                if depth >= hops:
                    continue
                edges = db.execute("""
                    SELECT subject, relation, object, source FROM edge
                    WHERE subject = ? OR object = ?
                    ORDER BY subject, relation, object, source LIMIT 40
                """, (name, name))
                for subject, relation, obj, source in edges:
                    if source not in seen_sources:
                        results.append((source, f"{subject} → {relation} → {obj}"))
                        seen_sources.add(source)
                        if len(results) >= limit:
                            break
                    neighbor = obj if name == subject else subject
                    if neighbor not in visited and len(visited) < 80:
                        visited.add(neighbor)
                        queue.append((neighbor, depth + 1))
            return results
