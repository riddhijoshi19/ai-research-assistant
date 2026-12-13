# AI Research Assistant | Retrieval benchmark

**Dec 13, 2026 · Pre-deployment report · Live retrieval complete**

**What I wanted to learn:** Does graph-assisted search put useful evidence in front of the model more often than vector search, especially when a question needs two documents?

## What the app already demonstrated live

On the original two-PDF Atlas demo, both modes returned the same three pages but ranked them differently. At the top-two cutoff, GraphRAG kept Atlas p. 2 (the payment handoff) and Ledger p. 2 (what happens without a fraud decision). Vector search put a general Atlas page second and Ledger p. 2 third. The app’s GraphRAG answer said the reservation stays pending and cited both relevant pages. This is one observed example on the original corpus, not the result of running the expanded benchmark or a comparison of two generated answers.

## Benchmark design

- **Data:** Four synthetic PDFs, two pages each. Fifteen questions: five single-page, five cross-document, five unanswerable. These are written before running the comparison. The original Atlas demo is included as a regression check and separately identified as a known example.
- **Fair comparison:** Same four PDFs, same questions, same embedding and chunk limits, two passages for each mode. Compare the page IDs retrieved by vector search and graph-assisted retrieval with vector fallback. For the live answer comparison, use the same generator and prompt for both.
- **Retrieval score:** Count a success only if *every required page* appears in the top two returned passages. Two chunks from the same page count as one page. Gold pages are fixed in `questions.json`. Unanswerable questions are excluded from this metric.
- **Answer score:** For answerable questions, manually mark whether the response got all required facts right without adding a material unsupported claim, and separately whether the sources it actually cites support those claims. For unanswerable questions, mark whether it explicitly says what the documents don’t establish without inventing an answer. Unanswerable does not mean no relevant passages will be retrieved.

## Live results: required pages in the top two

Riddhi ran the retrieval-only script against the configured local Gemini-backed API, with four PDFs and 15 questions. Ten had labeled answer pages; the five unanswerable questions were not used to score retrieval. No answers were generated or graded in this run.

| Required pages found in top two | Vector | Graph + vector fallback |
|---|---:|---:|
| Single-page questions | 5/5 | 5/5 |
| Multi-document questions | 2/5 | 1/5 |
| All answerable questions | 7/10 | 6/10 |
| New multi-document questions only (Atlas demo excluded) | 2/4 | 1/4 |

Graph mode fell back entirely to vector search on **3 of the 15 questions**. That is a fallback count, not a success count. On this corpus, the vector baseline retrieved all required pages for one more question. This does not establish a general advantage for vector search or show which mode writes better answers. The original two-PDF Atlas demo used a different corpus and is reported separately.

**Recommendation:** Keep vector search as the default for the demo and GraphRAG as an opt-in comparison. Before tuning, inspect the specific misses in `live-results/results.json`. One next experiment is to reserve a passage slot for vector results, then test it on fresh questions. That is a hypothesis, not a measured fix.

**Not measured:** Answer correctness, whether citations support each claim, and abstention on unanswerable questions. To measure them, rerun the script with `--answers` and grade the generated CSV. The small, fictional corpus is a portfolio evaluation, not a general performance claim.

## Offline check: scorer and retrieval behavior

This ran through the app’s FastAPI endpoints, ChromaDB, and SQLite graph. It substituted TF-IDF vectors for Gemini embeddings and a rule that extracted three stated dependency links for Gemini’s relation extraction. It generated **no answers**. This tests the evaluation and exposes ranking behavior; it **does not measure Gemini performance**.

| Required pages found in top two | Vector | Graph + vector fallback |
|---|---:|---:|
| Single-page questions | 5/5 | 3/5 |
| Multi-document questions | 3/5 | 3/5 |
| All answerable questions | 8/10 | 6/10 |
| New multi-document questions only (Atlas demo excluded) | 2/4 | 3/4 |

Graph mode fell back to vector search on 6 of 15 questions in this offline check.

- **Win (M02):** Asked what happens to payment authorization if Beacon is unavailable. Graph mode found Harbor p. 2 *and* Ledger p. 2. Vector found Harbor p. 2, but missed Ledger p. 2 at this cutoff.
- **Miss (S02):** Asked for Harbor’s review queue and timing. Vector found both facts on Harbor p. 1. Graph mode prioritized dependency pages instead and missed the relevant page. The fixed two-passage budget makes that tradeoff visible.
- **Sensitivity (M01):** The original Atlas live demo favored graph-assisted ranking at two pages; this different four-document offline setup favored vector. The methods, extraction and corpus changed together, so we cannot isolate which change caused the reversal.

## What I’d say in an interview

> I compared both modes on the same questions and labeled the supporting pages first. On the original two-PDF demo, the graph brought a key passage into the top two. On the larger live test, vector search found all the required evidence on seven of ten questions, versus six with graph-assisted retrieval. I’d keep vector as the default and use the per-question misses to decide what to improve. That result is about evidence retrieval, not answer quality.
