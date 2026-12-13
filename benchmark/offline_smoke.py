"""Exercise real retrieval and persistence with model-independent stand-ins."""
import math
import os
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import fitz
from fastapi.testclient import TestClient
from run_benchmark import FILES, ROOT, run

ENTITIES = {
    "Atlas Booking Service": "Ledger Payment Service",
    "Ledger Payment Service": "Harbor Fraud Checker",
    "Harbor Fraud Checker": "Beacon Rules Service",
}

def words(text):
    return re.findall(r"[a-z]+", text.lower())

def run_smoke(tmp):
    os.environ["RESEARCH_DATA_DIR"] = tmp
    from app.main import app
    from app.services.graph_service import index_document

    counts = []
    for name in FILES:
        with fitz.open(ROOT / "documents" / name) as doc:
            counts.extend(Counter(words(page.get_text())) for page in doc)
    vocab = sorted(set().union(*counts))
    weights = {term: 1 + math.log((len(counts) + 1) / (sum(term in c for c in counts) + 1)) for term in vocab}

    def embedding(text):
        freq = Counter(words(text))
        vector = [freq[term] * weights[term] for term in vocab]
        norm = math.sqrt(sum(x*x for x in vector)) or 1
        return [x / norm for x in vector]

    def extract(chunks):
        for c in chunks:
            normalized = " ".join(c["text"].split())
            for left, right in ENTITIES.items():
                quote = f"{left} depends on {right}."
                if quote in normalized:
                    yield dict(chunk_id=str(c["chunk_id"]), subject=left, relationship="depends on", object=right, quote=quote)

    with (
        TestClient(app) as client,
        patch("app.api.upload_routes.create_embeddings_for_chunks", side_effect=lambda c: [{**x, "embedding": embedding(x["text"])} for x in c]),
        patch("app.api.upload_routes.index_document", side_effect=lambda c, i: index_document(c, i, extract=lambda batch: list(extract(batch)))),
        patch("app.api.query_routes.create_embedding", side_effect=embedding),
    ):
        for name in FILES:
            with (ROOT / "documents" / name).open("rb") as doc:
                response = client.post("/upload", data={"graph_index": "true"}, files={"file": (name, doc, "application/pdf")})
                response.raise_for_status()
        def get(path, params=None):
            response = client.get(path, params=params)
            response.raise_for_status()
            return response.json()
        rows = run(get, ROOT / "offline-results", profile="offline retrieval smoke: TF-IDF vectors and three rule-extracted edges; no Gemini")
        assert len(rows) == 30
        assert any(r["mode"] == "graph" and r["retrieval_used"] == "graph" for r in rows)
        assert any(r["mode"] == "graph" and r["retrieval_used"] == "vector" for r in rows)

if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run_smoke(tmp)
