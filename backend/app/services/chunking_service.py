# def chunk_text_by_page(pages: list[dict], chunk_size: int = 800, overlap: int = 150) -> list[dict]:
#     """
#     Splits page-wise PDF text into overlapping chunks.

#     Each chunk keeps page number metadata for citations.
#     """

#     chunks = []

#     for page in pages:
#         page_number = page["page_number"]
#         text = page["text"]

#         start = 0

#         while start < len(text):
#             end = start + chunk_size
#             chunk_text = text[start:end]

#             if chunk_text.strip():
#                 chunks.append({
#                     "page_number": page_number,
#                     "text": chunk_text.strip()
#                 })

#             start = end - overlap

#     return chunks


from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_text_by_page(
    pages: list[dict],
    chunk_size: int = 800,
    overlap: int = 150
) -> list[dict]:
    """
    Splits page-wise PDF text into cleaner overlapping chunks.

    Uses RecursiveCharacterTextSplitter so chunks are split around
    paragraphs, lines, sentences, and words instead of blindly cutting
    at fixed character positions.
    """

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ]
    )

    chunks = []
    chunk_id = 0

    for page in pages:
        page_number = page["page_number"]
        text = page["text"]

        split_texts = splitter.split_text(text)

        for split_text in split_texts:
            if split_text.strip():
                chunks.append({
                    "chunk_id": chunk_id,
                    "page_number": page_number,
                    "text": split_text.strip()
                })
                chunk_id += 1

    return chunks