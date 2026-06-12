from pathlib import Path
import fitz


def extract_text_from_pdf(file_path: Path) -> list[dict]:
    """
    Extracts text from a PDF page by page.

    Returns:
    [
        {"page_number": 1, "text": "..."},
        {"page_number": 2, "text": "..."}
    ]
    """

    document = fitz.open(file_path)
    pages = []

    for page_index, page in enumerate(document):
        text = page.get_text()

        pages.append({
            "page_number": page_index + 1,
            "text": text.strip()
        })

    document.close()
    return pages