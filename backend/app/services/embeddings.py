"""Query embeddings. The same model (bge-m3, 1024 dims) that embedded the corpus must be used here."""

from __future__ import annotations

import asyncio
import threading
from functools import lru_cache

from app.config import get_settings

MODEL_NAME = "BAAI/bge-m3"
DIMENSIONS = 1024

_lock = threading.Lock()


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    import torch

    settings = get_settings()
    device = settings.embedding_device or (
        "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    )
    return SentenceTransformer(MODEL_NAME, device=device)


def _encode(text: str) -> list[float]:
    with _lock:  # one encode at a time keeps memory bounded on small machines
        vector = _model().encode([text], normalize_embeddings=True)[0]
    return [float(x) for x in vector]


async def embed_query(text: str) -> list[float]:
    """Embed a user query without blocking the event loop."""
    return await asyncio.to_thread(_encode, text)


def vector_literal(vector: list[float]) -> str:
    """pgvector text form, e.g. "[0.1,0.2]". Pass with CAST(:v AS vector)."""
    return "[" + ",".join(f"{x:.7f}" for x in vector) + "]"
