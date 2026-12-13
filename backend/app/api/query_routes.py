from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from app.services.embedding_service import create_embedding
from app.services.graph_service import retrieve
from app.services.llm_service import generate_answer

router = APIRouter(
    tags=["Query"]
)


@router.get("/search")
def search_documents(
    query: str = Query(..., min_length=1, max_length=4000),
    top_k: int = Query(3, ge=1, le=10),
    mode: Literal["vector", "graph"] = "vector"
):
    query_embedding = create_embedding(query)

    results, used_mode = retrieve(query, query_embedding, top_k, mode)

    return {
        "query": query,
        "retrieval_requested": mode,
        "retrieval_used": used_mode,
        "top_k": top_k,
        "results": results
    }


@router.get("/compare")
def compare_retrieval(
    query: str = Query(..., min_length=1, max_length=4000),
    top_k: int = Query(3, ge=1, le=10),
):
    embedding = create_embedding(query)
    vector, _ = retrieve(query, embedding, top_k, "vector")
    graph, graph_used = retrieve(query, embedding, top_k, "graph")
    return {"vector": vector, "graph": graph, "graph_used": graph_used}


@router.get("/ask")
def ask_question(
    query: str = Query(..., min_length=1, max_length=4000),
    top_k: int = Query(3, ge=1, le=10),
    mode: Literal["vector", "graph"] = "vector"
):
    query_embedding = create_embedding(query)

    retrieved_chunks, used_mode = retrieve(query, query_embedding, top_k, mode)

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
        "retrieval_requested": mode,
        "retrieval_used": used_mode,
        "retrieved_chunks": retrieved_chunks,
        "response": response
    }