"""Document inventory, removal, and cited page previews."""
from uuid import UUID

import fitz
from fastapi import APIRouter, HTTPException, Path as RoutePath
from fastapi.responses import Response

from app.db.chat_store import forget_document
from app.db.graph_store import GraphStore, data_dir
from app.db.vector_store import collection, library_write_lock

router = APIRouter(prefix="/documents", tags=["Library"])


@router.get("")
def list_documents():
    docs = {}
    for meta in collection.get(include=["metadatas"])["metadatas"]:
        doc_id = meta["document_id"]
        row = docs.setdefault(doc_id, {
            "document_id": doc_id, "filename": meta.get("filename", "Untitled PDF"),
            "chunk_count": 0, "status": "ready",
        })
        row["chunk_count"] += 1
    return {"documents": list(docs.values())}


@router.delete("/{document_id}", status_code=204)
def remove_document(document_id: UUID):
    doc_id = str(document_id)
    where = {"document_id": doc_id}
    with library_write_lock:
        if not collection.get(where=where, limit=1)["ids"]:
            raise HTTPException(404, "Document is not in the library.")
        # Keep the catalog entry until cleanup succeeds so a failed operation can be retried.
        forget_document(doc_id)
        GraphStore().remove_document(doc_id)
        (data_dir() / "uploaded_pdfs" / f"{doc_id}.pdf").unlink(missing_ok=True)
        collection.delete(where=where)
    return Response(status_code=204)


@router.get("/{document_id}/pages/{page_number}", response_class=Response)
def preview_page(document_id: UUID, page_number: int = RoutePath(ge=1)):
    if not collection.get(where={"document_id": str(document_id)}, limit=1)["ids"]:
        raise HTTPException(404, "Document is not in the library.")
    directory = data_dir() / "uploaded_pdfs"
    matches = [
        p for p in directory.glob(f"{document_id}.*")
        if p.is_file() and p.suffix.lower() == ".pdf"
    ]
    if not matches:
        raise HTTPException(404, "Original PDF is unavailable. Re-add it to preview pages.")
    try:
        with fitz.open(matches[0]) as pdf:
            if page_number > len(pdf):
                raise HTTPException(404, "Page does not exist.")
            page = pdf[page_number - 1]
            scale = min(1.5, 1400 / max(page.rect.width, page.rect.height, 1))
            png = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).tobytes("png")
    except (RuntimeError, ValueError):
        raise HTTPException(422, "This page could not be previewed.") from None
    return Response(png, media_type="image/png", headers={"Cache-Control": "no-store"})
