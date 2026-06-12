from fastapi import APIRouter, HTTPException, Query

from app.services.embedding_service import create_embedding
from app.db.vector_store import search_similar_chunks
from app.services.llm_service import generate_answer

router = APIRouter(
    tags=["Query"]
)


@router.get("/search")
def search_documents(
    query: str = Query(..., min_length=1),
    top_k: int = Query(3, ge=1, le=10)
):
    query_embedding = create_embedding(query)

    results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=top_k
    )

    return {
        "query": query,
        "top_k": top_k,
        "results": results
    }


@router.get("/ask")
def ask_question(
    query: str = Query(..., min_length=1),
    top_k: int = Query(3, ge=1, le=10)
):
    query_embedding = create_embedding(query)

    retrieved_chunks = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=top_k
    )

    if not retrieved_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant chunks found. Upload a PDF first."
        )

    response = generate_answer(
        query=query,
        retrieved_chunks=retrieved_chunks
    )

    return {
        "query": query,
        "retrieved_chunks": retrieved_chunks,
        "response": response
    }