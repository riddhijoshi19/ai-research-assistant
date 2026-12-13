"""Score the Research Assistant API. Only the included synthetic corpus is allowed."""
import argparse
import csv
import json
import os
from pathlib import Path
from time import perf_counter
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
FILES = sorted(p.name for p in (ROOT / "documents").glob("*.pdf"))
QUESTIONS = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
MODES = ("vector", "graph")


def run(get, out, *, answers=False, profile):
    out.mkdir(parents=True, exist_ok=True)
    names = sorted(d["filename"] for d in get("/documents")["documents"])
    if names != FILES:
        raise SystemExit("Use a separate benchmark workspace containing exactly the four sample PDFs.")
    results = []
    for case in QUESTIONS:
        gold = {(FILES[d - 1], p) for d, p in case["pages"]}
        for mode in MODES:
            params = {"query": case["q"], "mode": mode, "top_k": 2}
            start = perf_counter()
            retrieval = get("/search", params)
            ms = round((perf_counter() - start) * 1000, 1)
            ranked = [(c["filename"], c["page_number"]) for c in retrieval["results"]]
            hit = len(set(ranked) & gold)
            row = {
                "id": case["id"], "type": case["type"], "mode": mode,
                "question": case["q"], "gold_answer": case["answer"], "gold_pages": sorted(gold),
                "ranked": ranked, "hit": hit if gold else None, "all_pages": hit == len(gold) if gold else None,
                "retrieval_used": retrieval["retrieval_used"], "retrieval_ms": ms,
            }
            if answers:
                answer = get("/ask", params)
                row["answer"] = answer["response"]["answer"]
                row["answer_sources"] = [(c["filename"], c["page_number"]) for c in answer["retrieved_chunks"]]
            results.append(row)
    summary = {}
    for mode in MODES:
        subset = [r for r in results if r["mode"] == mode]
        summary[mode] = {
            label: [sum(r["all_pages"] is True for r in group), len(group)]
            for label, group in {
                "single": [r for r in subset if r["type"] == "single"],
                "multi": [r for r in subset if r["type"] == "multi"],
                "all_answerable": [r for r in subset if r["gold_pages"]],
                "new_multi_excluding_demo": [r for r in subset if r["type"] == "multi" and r["id"] != "M01"],
            }.items()
        }
        summary[mode]["graph_fallback"] = sum(r["retrieval_used"] == "vector" for r in subset) if mode == "graph" else None
    (out / "results.json").write_text(json.dumps({"profile": profile, "summary": summary, "cases": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    if answers:
        fields = ["id", "type", "mode", "question", "gold_answer", "gold_pages", "answer", "answer_sources", "answer_pass_0_or_1", "citations_pass_0_or_1", "abstention_pass_0_or_1", "notes"]
        with (out / "grade-answers.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(results)
    print(json.dumps({"profile": profile, **summary}, indent=2))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "live-results")
    parser.add_argument("--answers", action="store_true", help="Also call the generation model 30 times; score using the resulting CSV.")
    args = parser.parse_args()
    token = os.getenv("RESEARCH_API_TOKEN")
    def get(path, params=None):
        url = "http://127.0.0.1:8000" + path + ("?" + urlencode(params) if params else "")
        req = Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
        with urlopen(req, timeout=90) as response:
            return json.load(response)
    run(get, args.out, answers=args.answers, profile="local live API; configured models")
