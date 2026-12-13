# Run the Research Assistant benchmark

Start with [the report](REPORT.md). The included offline check ran without
Gemini. The steps below use your existing Gemini configuration to produce
the live scores. You don’t need an Azure account.

1. Extract the ZIP into the folder that contains the latest `compose.yaml`.
   It adds a `benchmark` folder without replacing app files or your `.env`.
2. In PowerShell, stop your normal Research Assistant stack to free its ports,
   then start a separate Compose project. Its library and chat use a different
   Docker volume, so your existing uploaded PDFs and history stay untouched.

   ```powershell
   docker compose stop
   docker compose -p research-benchmark up -d --build
   ```

3. Open http://localhost:8501. Add only the four PDFs in
   `benchmark\documents` with **Index relationships for GraphRAG** enabled.
   Verify that all four are ready, and check the messages for graph indexing
   failures before running. Use the same loaded library for both modes.
4. In that PowerShell window, run:

   ```powershell
   py -3 .\benchmark\run_benchmark.py --answers
   ```

   If your machine uses `python` instead of `py -3`, substitute `python`.
   The script uses only the Python standard library. It reads the local API
   on port 8000. If you configured an optional backend token, it needs the
   same `RESEARCH_API_TOKEN` in the terminal environment. Do not share either
   token or key. Leave out `--answers` to run *only retrieval*. With
   `--answers`, it requests 30 model answers (plus embedding calls); normal
   Gemini quota and billing apply. No API keys are written to the results.
5. Open `benchmark\live-results\results.json` for retrieval counts and
   `grade-answers.csv` for manual review. For each answerable row, grade
   answer correctness and citations as separate 1/0 values; compare the
   citations in the answer to the gold pages and verify they support all
   claims. `answer_sources` are retrieved pages, not proof of citation.
   For each unanswerable row, use only the abstention column, 1 if it
   explicitly acknowledges missing evidence and doesn’t invent an answer.
6. Stop the benchmark when finished:
   ```powershell
   docker compose -p research-benchmark stop
   ```

If you change the retrieval policy based on these results, write a new
test set before claiming improvement. The report and result files use only
fictional documents. No Azure resources were created.
