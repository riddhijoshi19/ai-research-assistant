"""Rebuild the two additional fictional PDFs with PyMuPDF."""
from pathlib import Path
import fitz

ROOT = Path(__file__).parent / "documents"
DOCS = {
    "03-harbor-fraud-runbook.pdf": [
        ("Review procedure",
         "Harbor Fraud Checker escalates a flagged authorization to manual review after exactly ten minutes. The review queue is called Harbor Exceptions. Analysts record an allow or block decision in the queue."),
        ("Decision handoff",
         "Harbor Fraud Checker depends on Beacon Rules Service. If Beacon Rules Service is unavailable, Harbor Fraud Checker does not return a decision to Ledger Payment Service. It does not send an allow or block decision until the rule check completes."),
    ],
    "04-beacon-rules-guide.pdf": [
        ("Rule verification",
         "Beacon Rules Service verifies the signature on a rules bundle before activation. If signature verification fails, the new bundle is rejected and the last verified bundle remains active. The verification log records the bundle version."),
        ("Cache policy",
         "Beacon Rules Service refreshes its verified rules cache every fifteen minutes. If the configuration provider times out, it keeps the last verified rules until the next refresh. A cache refresh is separate from the service being unavailable."),
    ],
}

if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    for filename, pages in DOCS.items():
        with fitz.open() as pdf:
            for i, (title, body) in enumerate(pages, 1):
                page = pdf.new_page(width=595, height=842)
                blue = (.10, .18, .30)
                page.insert_text((56, 58), "RESEARCH ASSISTANT / BENCHMARK DOCUMENT", fontsize=10, color=blue)
                page.insert_text((56, 122), title, fontsize=26, fontname="hebo", color=blue)
                assert page.insert_textbox(fitz.Rect(56, 165, 535, 650), body, fontsize=13, lineheight=1.5) >= 0
                page.insert_text((56, 788), f"Fictional benchmark data   |   Page {i} of 2", fontsize=10, color=blue)
            pdf.save(ROOT / filename)
