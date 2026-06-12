from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import shutil
import uuid

from app.services.pdf_service import extract_text_from_pdf
from app.services.chunking_service import chunk_text_by_page
from app.services.embedding_service import create_embeddings_for_chunks
from app.db.vector_store import add_chunks_to_vector_store

router = APIRouter(
    prefix="/upload",
    tags=["Upload"]
)

UPLOAD_DIR = Path("app/storage/uploaded_pdfs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("")
def upload_pdf(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    document_id = str(uuid.uuid4())
    file_extension = Path(file.filename).suffix
    saved_filename = f"{document_id}{file_extension}"
    file_path = UPLOAD_DIR / saved_filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = file_path.stat().st_size

    pages = extract_text_from_pdf(file_path)
    page_count = len(pages)

    chunks = chunk_text_by_page(pages)
    chunk_count = len(chunks)

    text_preview = pages[0]["text"][:500] if pages else ""
    first_chunk_preview = chunks[0]["text"][:600] if chunks else ""

    embedded_chunks = create_embeddings_for_chunks(chunks)

    add_chunks_to_vector_store(
        embedded_chunks=embedded_chunks,
        document_id=document_id,
        filename=file.filename
    )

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
        "message": "PDF uploaded, chunked, embedded, and stored successfully"
    }