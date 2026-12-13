# AI Research Assistant

Ask questions across PDFs, compare vector search with graph-assisted retrieval, and open the exact page behind an answer. A single-workspace portfolio prototype built with Streamlit, FastAPI, Gemini, ChromaDB, SQLite, and PyMuPDF.

## What it does

- Indexes searchable PDFs, skips identical uploads, and lets you remove documents and their indexed evidence.
- Offers vector retrieval and GraphRAG with vector fallback. Compare their top passages without generating another answer.
- Shows cited PDF pages and saves the most recent 50 exchanges on the local Docker volume. New questions retrieve independently of prior chat.
- Uses a small custom graph: Gemini proposes links during indexing, and the app checks that each supporting quote exists in the original passage. Exact entity mentions seed a search up to two hops; vector results fill unused slots. This is not Microsoft's GraphRAG package.

## Run locally

Install Docker Desktop, then use PowerShell in the project directory:

```powershell
Copy-Item .env.example .env
notepad .env
docker compose up -d --build
```

Put your own `GEMINI_API_KEY` in `.env`. Keep it out of Git. Open http://localhost:8501.
Both published ports bind to localhost. `docker compose stop` stops the app without removing the library volume. Don't use `down -v` if you want to keep it.

## Try the demo

Add `01-atlas-booking-guide.pdf` and `02-ledger-authorization-runbook.pdf` from `benchmark/documents/` with relationship indexing on. Ask:

> What happens to an Atlas Booking Service reservation if Harbor Fraud Checker doesn’t respond? Cite both documents.

Open the source pages, then expand **Compare retrieval** in the sidebar to inspect the two rankings. Removal is opt-in and also clears saved answers that used the removed PDF. Never upload personal or work files into a shared demo.

## What the benchmark showed

At a two-passage budget, the live run found all labeled source pages on **7/10** answerable questions using vector retrieval and **6/10** using GraphRAG. Both were **5/5** on single-page questions. Graph-assisted retrieval helped in the original two-document example but did not beat the baseline on the larger set. This is a small retrieval test, not an answer-quality result.

[Benchmark report](benchmark/REPORT.md) · [Reproduce the test](benchmark/README.md)

## Architecture

```text
Streamlit → FastAPI → Chroma vector search ──────────┐
                    → SQLite graph → source chunks ──┴→ Gemini → answer + citations
                    → original PDF page image
```

## Azure deployment

[Deploy both services on Azure Container Apps](docs/AZURE.md). The hosted design is a private, single-user demo: authenticated Streamlit frontend, internal FastAPI backend, runtime secrets, and disposable cloud storage. This repository does not claim a verified Azure deployment.
