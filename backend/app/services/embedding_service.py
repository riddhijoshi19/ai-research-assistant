from sentence_transformers import SentenceTransformer


model = SentenceTransformer("all-MiniLM-L6-v2")


def create_embedding(text: str) -> list[float]:
    embedding = model.encode(text)
    return embedding.tolist()


def create_embeddings_for_chunks(chunks: list[dict]) -> list[dict]:
    embedded_chunks = []

    for index, chunk in enumerate(chunks):
        embedding = create_embedding(chunk["text"])

        embedded_chunks.append({
            "chunk_id": index,
            "page_number": chunk["page_number"],
            "text": chunk["text"],
            "embedding": embedding
        })

    return embedded_chunks