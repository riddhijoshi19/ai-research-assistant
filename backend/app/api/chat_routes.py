from typing import Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app.api.query_routes import ask_question
from app.db import chat_store
from app.db.vector_store import collection, library_write_lock

router = APIRouter(prefix="/chat", tags=["Workspace chat"])


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=3, ge=1, le=10)
    mode: Literal["vector", "graph"] = "graph"


@router.get("")
def get_history():
    return {"entries": chat_store.history()}


@router.post("")
def ask_and_save(question: Question):
    text = question.question.strip()
    if not text:
        raise HTTPException(422, "Enter a question.")
    data = ask_question(query=text, top_k=question.top_k, mode=question.mode)
    entry = {"question": text, "data": data, "top_k": question.top_k}
    with library_write_lock:
        for doc_id in {c["document_id"] for c in data["retrieved_chunks"]}:
            if not collection.get(where={"document_id": doc_id}, limit=1)["ids"]:
                raise HTTPException(409, "The library changed while answering. Ask again.")
        chat_store.save(entry)
    return entry


@router.delete("", status_code=204)
def clear_history():
    with library_write_lock:
        chat_store.clear()
    return Response(status_code=204)
