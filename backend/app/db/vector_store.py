from threading import Lock

from app.db.graph_store import data_dir
import chromadb

CHROMA_DB_DIR = data_dir() / "chroma_db"
COLLECTION_NAME = "research_documents"
# Serialize index publication and removal within the single API process.
library_write_lock = Lock()

client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))

collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"description": "Stores PDF chunks and embeddings for the AI Research Assistant"}
)


def add_chunks_to_vector_store(
    embedded_chunks: list[dict],
    document_id: str,
    filename: str
) -> None:
    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for chunk in embedded_chunks:
        chunk_unique_id = f"{document_id}_{chunk['chunk_id']}"

        ids.append(chunk_unique_id)
        documents.append(chunk["text"])
        embeddings.append(chunk["embedding"])
        metadatas.append({
            "document_id": document_id,
            "filename": filename,
            "chunk_id": chunk["chunk_id"],
            "page_number": chunk["page_number"]
        })

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )


def search_similar_chunks(
    query_embedding: list[float],
    top_k: int = 3
) -> list[dict]:
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )

    retrieved_chunks = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for document, metadata, distance in zip(documents, metadatas, distances):
        retrieved_chunks.append({
            "document_id": metadata["document_id"],
            "filename": metadata.get("filename", "unknown"),
            "page_number": metadata["page_number"],
            "chunk_id": metadata["chunk_id"],
            "text": document,
            "distance": distance
        })

    return retrieved_chunks


def get_chunks_by_id(ids: list[str]) -> dict:
    results = collection.get(ids=ids, include=["documents", "metadatas"])
    return {
        chunk_key: {
            "document_id": metadata["document_id"],
            "filename": metadata.get("filename", "unknown"),
            "page_number": metadata["page_number"],
            "chunk_id": metadata["chunk_id"],
            "text": text,
            "distance": None,
        }
        for chunk_key, text, metadata in zip(
            results["ids"], results["documents"], results["metadatas"]
        )
    }
