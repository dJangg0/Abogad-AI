from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import chat, flashcards, laws
from app.config import get_settings
from app.db import dispose_engine, get_engine
from app.disclaimer import DISCLAIMER_TEXT
from sqlalchemy import text


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await dispose_engine()


app = FastAPI(title="Abogad-AI API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(laws.router)
app.include_router(chat.router)
app.include_router(flashcards.router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    """Liveness. Does not touch the database."""
    return {"status": "ok"}


@app.get("/api/health/db")
async def health_db() -> dict[str, str]:
    """Readiness: database reachable and pgvector installed."""
    async with get_engine().connect() as conn:
        row = (await conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'"))).one_or_none()
    if row is None:
        return {"status": "error", "detail": "pgvector extension is not installed"}
    return {"status": "ok", "pgvector": row[0]}


@app.get("/api/disclaimer")
async def disclaimer() -> dict[str, str]:
    return {"text": DISCLAIMER_TEXT}
