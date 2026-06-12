from fastapi import FastAPI
from app.api.upload_routes import router as upload_router
from app.api.query_routes import router as query_router

app = FastAPI(
    title="AI Research Assistant",
    description="A research workspace for document Q&A, citations, notes, and study support.",
    version="0.1.0"
)

app.include_router(upload_router)
app.include_router(query_router)

@app.get("/")
def root():
    return {"message": "AI Research Assistant backend is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}