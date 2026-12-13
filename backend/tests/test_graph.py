import os
import tempfile
import unittest
from unittest.mock import patch

import fitz
from fastapi.testclient import TestClient


class GraphIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = patch.dict(os.environ, {"RESEARCH_DATA_DIR": cls.tmp.name})
        cls.env.start()
        from app.main import app
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.env.stop()
        cls.tmp.cleanup()

    @staticmethod
    def pdf(text):
        with fitz.open() as doc:
            doc.new_page().insert_text((72, 72), text)
            return doc.tobytes()

    def test_cross_document_evidence(self):
        def fake_model_extract(chunks):
            chunk = chunks[0]
            a, b = (
                ("Booking Service", "Payment Service")
                if "Booking Service" in chunk["text"]
                else ("Payment Service", "Fraud Checker")
            )
            return [
                {"chunk_id": str(chunk["chunk_id"]), "subject": a, "object": b, "relationship": "depends on", "quote": chunk["text"]},
                {"chunk_id": str(chunk["chunk_id"]), "subject": a, "object": "Fake Service", "relationship": "depends on", "quote": "Fabricated quote"},
            ]

        from app.services.graph_service import index_document

        def add_graph(chunks, doc_id):
            return index_document(chunks, doc_id, extract=fake_model_extract)

        def embed(chunks):
            # Force the vector baseline to rank the second document lower.
            return [{**c, "embedding": [1.0, 0.0] if "Booking" in c["text"] else [0.0, 1.0]} for c in chunks]

        with (
            patch("app.api.upload_routes.create_embeddings_for_chunks", side_effect=embed),
            patch("app.api.upload_routes.index_document", side_effect=add_graph),
            patch("app.api.query_routes.create_embedding", return_value=[1.0, 0.0]),
            patch("app.api.query_routes.generate_answer", return_value={"answer": "stubbed model", "citations": []}),
        ):
            for name, text in [
                ("booking.pdf", "Booking Service depends on Payment Service."),
                ("payments.pdf", "Payment Service depends on Fraud Checker."),
            ]:
                payload = self.pdf(text)
                res = self.client.post("/upload", data={"graph_index": "true"}, files={"file": (name, payload, "application/pdf")})
                self.assertEqual(res.status_code, 200, res.text)
                self.assertEqual(res.json()["graph_edges"], 1)
                with patch("app.api.upload_routes.create_embeddings_for_chunks", side_effect=AssertionError("Duplicate was re-embedded")) as embed_again:
                    duplicate = self.client.post("/upload", files={"file": ("renamed.pdf", payload, "application/pdf")})
                embed_again.assert_not_called()
                self.assertEqual(duplicate.json(), {"upload_status": "duplicate", "document_id": res.json()["document_id"], "filename": name})
            library = self.client.get("/documents").json()["documents"]
            self.assertEqual({row["filename"] for row in library}, {"booking.pdf", "payments.pdf"})
            doc_id = library[0]["document_id"]
            preview = self.client.get(f"/documents/{doc_id}/pages/1")
            self.assertEqual(preview.status_code, 200)
            self.assertTrue(preview.content.startswith(b"\x89PNG"))
            self.assertEqual(self.client.get(f"/documents/{doc_id}/pages/2").status_code, 404)
            question = "What does Booking Service depend on?"
            graph = self.client.get("/ask", params={"query": question, "mode": "graph", "top_k": 2}).json()
            self.assertEqual(graph["retrieval_used"], "graph")
            self.assertEqual({c["filename"] for c in graph["retrieved_chunks"]}, {"booking.pdf", "payments.pdf"})
            self.assertTrue(all(c["page_number"] == 1 and c["distance"] is None and c["graph_edge"] for c in graph["retrieved_chunks"]))
            baseline = self.client.get("/search", params={"query": question, "top_k": 2}).json()
            self.assertEqual(baseline["retrieval_used"], "vector")
            self.assertTrue(all("graph_edge" not in c for c in baseline["results"]))
            fallback = self.client.get("/search", params={"query": "unknown", "mode": "graph"}).json()
            self.assertEqual(fallback["retrieval_requested"], "graph")
            self.assertEqual(fallback["retrieval_used"], "vector")
            comparison = self.client.get("/compare", params={"query": question, "top_k": 2}).json()
            self.assertEqual(comparison["graph_used"], "graph")
            self.assertTrue(all("graph_edge" in c for c in comparison["graph"]))
            self.assertTrue(all("graph_edge" not in c for c in comparison["vector"]))

            saved = self.client.post("/chat", json={"question": question, "mode": "graph", "top_k": 2})
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(self.client.get("/chat").json()["entries"], [saved.json()])
            from app.db.graph_store import GraphStore, data_dir
            self.assertTrue((data_dir() / "chat.sqlite3").is_file())

            removed = next(r["document_id"] for r in library if r["filename"] == "payments.pdf")
            retained = next(r["document_id"] for r in library if r["filename"] == "booking.pdf")
            with patch.dict(os.environ, {"RESEARCH_API_TOKEN": "example-test-token"}):
                self.assertEqual(self.client.delete(f"/documents/{removed}").status_code, 401)
            self.assertEqual(self.client.delete(f"/documents/{removed}").status_code, 204)
            self.assertEqual(self.client.get("/chat").json()["entries"], [])
            self.assertEqual(self.client.delete(f"/documents/{removed}").status_code, 404)
            self.assertEqual(self.client.delete("/documents/not-a-uuid").status_code, 422)
            self.assertFalse((data_dir() / "uploaded_pdfs" / f"{removed}.pdf").exists())
            self.assertEqual(self.client.get(f"/documents/{removed}/pages/1").status_code, 404)
            self.assertEqual(self.client.get(f"/documents/{retained}/pages/1").status_code, 200)
            self.assertEqual([r["document_id"] for r in self.client.get("/documents").json()["documents"]], [retained])
            self.assertTrue(all(not source.startswith(removed) for source, _ in GraphStore().expand("Payment Service")))
            comparison = self.client.get("/compare", params={"query": question, "top_k": 2}).json()
            for mode in ("graph", "vector"):
                self.assertEqual([c["document_id"] for c in comparison[mode]], [retained])
            self.assertEqual(self.client.post("/chat", json={"question": question}).status_code, 200)
            self.assertEqual(len(self.client.get("/chat").json()["entries"]), 1)
            self.assertEqual(self.client.delete("/chat").status_code, 204)
            self.assertEqual(self.client.get("/chat").json()["entries"], [])
            self.assertEqual(len(self.client.get("/documents").json()["documents"]), 1)

    def test_private_backend(self):
        with patch.dict(os.environ, {"RESEARCH_API_TOKEN": "example-test-token"}):
            self.assertEqual(self.client.get("/health").status_code, 200)
            self.assertEqual(self.client.get("/search").status_code, 401)
            self.assertEqual(self.client.get("/documents").status_code, 401)
            response = self.client.get("/search", headers={"Authorization": "Bearer example-test-token"})
            self.assertEqual(response.status_code, 422)  # Authorized; missing query.

    def test_failed_embedding_is_not_listed_as_ready(self):
        with patch("app.api.upload_routes.create_embeddings_for_chunks", side_effect=RuntimeError):
            files = {"file": ("failed.pdf", self.pdf("A failed document."), "application/pdf")}
            self.assertEqual(self.client.post("/upload", files=files).status_code, 502)
        filenames = {r["filename"] for r in self.client.get("/documents").json()["documents"]}
        self.assertNotIn("failed.pdf", filenames)

    def test_cloud_auth_fails_closed_if_token_is_missing(self):
        with patch.dict(os.environ, {"RESEARCH_REQUIRE_AUTH": "true", "RESEARCH_API_TOKEN": ""}):
            self.assertEqual(self.client.get("/health").status_code, 200)
            self.assertEqual(self.client.get("/documents").status_code, 503)
            self.assertEqual(self.client.delete("/chat").status_code, 503)

    def test_rejects_invalid_pdf(self):
        r = self.client.post("/upload", files={"file": ("bad.pdf", b"garbage", "application/pdf")})
        self.assertEqual(r.status_code, 422)
