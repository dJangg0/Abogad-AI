"""Compute dense embeddings (BAAI/bge-m3, 1024 dimensions) for provisions that have none.

The text embedded is `law_provisions.embedding_text`, which already carries the statute and
hierarchy context (HANDOFF.md, section 3). Re-running only processes rows with a NULL embedding.
Requires the optional extra: `uv sync --extra embed`.
"""

from __future__ import annotations

import os
import time

import psycopg

MODEL_NAME = "BAAI/bge-m3"
EMBEDDING_DIM = 1024

SELECT_PENDING = """
SELECT p.id, p.embedding_text
FROM law_provisions p
JOIN laws l ON l.id = p.law_id
WHERE p.embedding IS NULL
ORDER BY l.slug, p.sort_order
"""

UPDATE_EMBEDDING = "UPDATE law_provisions SET embedding = %s::vector WHERE id = %s"


def _pick_device() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def _vector_literal(vector) -> str:
    return "[" + ",".join(f"{x:.7f}" for x in vector) + "]"


def run(database_url: str, batch_size: int = 16, limit: int | None = None) -> int:
    from sentence_transformers import SentenceTransformer

    with psycopg.connect(database_url) as conn:
        rows = conn.execute(SELECT_PENDING).fetchall()
    if limit:
        rows = rows[:limit]
    if not rows:
        print("Nothing to embed: every provision already has an embedding.")
        return 0

    device = os.environ.get("LAWAPP_EMBED_DEVICE") or _pick_device()
    print(f"Loading {MODEL_NAME} on {device} (first run downloads about 2 GB)...")
    model = SentenceTransformer(MODEL_NAME, device=device)
    dim = getattr(model, "get_embedding_dimension", None) or model.get_sentence_embedding_dimension
    if dim() != EMBEDDING_DIM:
        raise RuntimeError("Model dimension does not match the vector(1024) column.")

    started = time.time()
    done = 0
    with psycopg.connect(database_url) as conn:
        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            texts = [row[1] for row in batch]
            vectors = model.encode(texts, batch_size=batch_size, normalize_embeddings=True)
            with conn.cursor() as cur:
                cur.executemany(
                    UPDATE_EMBEDDING,
                    [(_vector_literal(vec), row[0]) for row, vec in zip(batch, vectors)],
                )
            conn.commit()
            done += len(batch)
            elapsed = time.time() - started
            print(f"embedded {done}/{len(rows)} ({elapsed:.0f}s)", flush=True)
    return done
