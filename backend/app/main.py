import os
import secrets

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.api.chat_routes import router as chat_router
from app.api.upload_routes import router as upload_router
from app.api.library_routes import router as library_router
from app.api.query_routes import router as query_router

app = FastAPI(
    title="AI Research Assistant",
    description="A research workspace for document Q&A, citations, notes, and study support.",
    version="0.1.0"
)

@app.middleware("http")
async def protect_demo(request: Request, call_next):
    token = os.getenv("RESEARCH_API_TOKEN")
    require_auth = os.getenv("RESEARCH_REQUIRE_AUTH", "").strip().lower() in {"1", "true", "yes"}
    if request.url.path != "/health" and require_auth and not token:
        return JSONResponse({"detail": "Backend authentication is not configured"}, status_code=503)
    if token and request.url.path not in {"/", "/health"}:
        supplied = request.headers.get("Authorization", "").encode()
        if not secrets.compare_digest(supplied, f"Bearer {token}".encode()):
            return JSONResponse({"detail": "Unauthorized"}, status_code=401)
    return await call_next(request)


app.include_router(upload_router)
app.include_router(query_router)
app.include_router(library_router)
app.include_router(chat_router)

@app.get("/")
def root():
    return {"message": "AI Research Assistant backend is running"}


@app.get("/health")
def health_check():
    return {"status": "ok"}