from fastapi import Form, APIRouter, UploadFile, File, HTTPException
from hashlib import file_digest
import shutil
import logging
import uuid

import fitz

from app.db.graph_store import data_dir
from app.services.graph_service import index_document
from app.services.pdf_service import extract_text_from_pdf
from app.services.chunking_service import chunk_text_by_page
from app.services.embedding_service import create_embeddings_for_chunks
from app.db.vector_store import add_chunks_to_vector_store, collection, library_write_lock

router = APIRouter(
    prefix="/upload",
    tags=["Upload"]
)

UPLOAD_DIR = data_dir() / "uploaded_pdfs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def existing_pdf(file_path, file_size, digest):
    """Match bytes regardless of filename, including already indexed older uploads."""
    indexed = {
        meta["document_id"]: meta.get("filename", "Untitled PDF")
        for meta in collection.get(include=["metadatas"])["metadatas"]
    }
    for path in UPLOAD_DIR.glob("*.pdf"):
        if path == file_path or path.stem not in indexed:
            continue
        if path.stat().st_size == file_size:
            with path.open("rb") as existing:
                if file_digest(existing, "sha256").digest() == digest:
                    return {
                        "upload_status": "duplicate",
                        "document_id": path.stem,
                        "filename": indexed[path.stem],
                    }
    return None


@router.post("")
def upload_pdf(file: UploadFile = File(...), graph_index: bool = Form(False)):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    if file.size is not None and file.size > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF exceeds the 10 MB upload limit.")

    document_id = str(uuid.uuid4())
    saved_filename = f"{document_id}.pdf"
    file_path = UPLOAD_DIR / saved_filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = file_path.stat().st_size
    with file_path.open("rb") as saved:
        digest = file_digest(saved, "sha256").digest()
    with library_write_lock:
        duplicate = existing_pdf(file_path, file_size, digest)
    if duplicate:
        file_path.unlink()
        return duplicate

    try:
        pages = extract_text_from_pdf(file_path)
    except (fitz.FileDataError, RuntimeError, ValueError):
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="PDF could not be read.") from None
    page_count = len(pages)

    chunks = chunk_text_by_page(pages)
    chunk_count = len(chunks)

    text_preview = pages[0]["text"][:500] if pages else ""
    first_chunk_preview = chunks[0]["text"][:600] if chunks else ""

    if not chunks:
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail="No readable text in this PDF.")

    try:
        embedded_chunks = create_embeddings_for_chunks(chunks)
    except Exception:
        file_path.unlink(missing_ok=True)
        logging.getLogger(__name__).warning("Embedding failed for %s", document_id)
        raise HTTPException(
            502, "Could not index this PDF. Check the Gemini key or quota, then try again."
        ) from None

    with library_write_lock:
        # Recheck before publishing in case another upload finished while we embedded.
        duplicate = existing_pdf(file_path, file_size, digest)
        if duplicate:
            file_path.unlink()
            return duplicate
        try:
            add_chunks_to_vector_store(
                embedded_chunks=embedded_chunks,
                document_id=document_id,
                filename=file.filename or "Untitled PDF",
            )
        except Exception:
            file_path.unlink(missing_ok=True)
            logging.getLogger(__name__).warning("Vector indexing failed for %s", document_id)
            raise HTTPException(
                502, "Could not index this PDF. Check the Gemini key or quota, then try again."
            ) from None

        graph_status, graph_edges = "off", 0
        if graph_index:
            try:
                graph_edges = index_document(chunks, document_id)
                graph_status = "indexed" if graph_edges else "no_relationships"
            except Exception:
                logging.getLogger(__name__).warning("Graph indexing failed for document %s", document_id)
                graph_status = "unavailable"  # The original vector index is still usable.

    embedding_dimension = len(embedded_chunks[0]["embedding"]) if embedded_chunks else 0

    return {
        "document_id": document_id,
        "filename": file.filename,
        "saved_filename": saved_filename,
        "file_size": file_size,
        "page_count": page_count,
        "chunk_count": chunk_count,
        "text_preview": text_preview,
        "first_chunk_preview": first_chunk_preview,
        "embedding_count": len(embedded_chunks),
        "embedding_dimension": embedding_dimension,
        "upload_status": "success",
        "graph_status": graph_status,
        "graph_edges": graph_edges,
        "message": "PDF uploaded, chunked, embedded, and stored successfully"
    }