"""Hybrid retrieval against the real corpus and real bge-m3 embeddings.

Skips until every provision is embedded (run `scripts.ingest_parquet embed` first).
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from app.db import dispose_engine, get_engine
from app.services.retrieval import hybrid_search, keyword_search


@pytest.fixture(autouse=True)
async def _fresh_engine():
    yield
    await dispose_engine()


async def _embedded_count() -> int:
    """Number of provisions with embeddings, or 0 unless every provision is embedded."""
    try:
        async with get_engine().connect() as conn:
            total, embedded = (
                await conn.execute(text("SELECT count(*), count(embedding) FROM law_provisions"))
            ).one()
            return embedded if embedded and embedded == total else 0
    except Exception:
        return 0


async def _session():
    from sqlalchemy.ext.asyncio import async_sessionmaker

    return async_sessionmaker(get_engine(), expire_on_commit=False)()


async def test_keyword_search_finds_exact_statute_number() -> None:
    if await _embedded_count() == 0:
        pytest.skip("no embeddings loaded")
    async with await _session() as s:
        hits = await keyword_search(s, "Article 308")
    assert any(h.law_slug == "rpc" and h.anchor_id == "art-308" for h in hits)


async def test_hybrid_finds_plain_english_question_in_the_right_law() -> None:
    if await _embedded_count() == 0:
        pytest.skip("no embeddings loaded")
    async with await _session() as s:
        hits = await hybrid_search(s, "Can my employer fire me without a reason?", limit=8)
    assert len(hits) == 8
    assert any(h.law_slug == "labor-code" for h in hits), [h.label for h in hits]


async def test_hybrid_respects_scope() -> None:
    if await _embedded_count() == 0:
        pytest.skip("no embeddings loaded")
    async with await _session() as s:
        hits = await hybrid_search(s, "penalties", law_slug="ra-10175", limit=8)
    assert hits and all(h.law_slug == "ra-10175" for h in hits)


async def test_hybrid_scores_are_descending_rrf() -> None:
    if await _embedded_count() == 0:
        pytest.skip("no embeddings loaded")
    async with await _session() as s:
        hits = await hybrid_search(s, "data privacy consent", limit=8)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert max(scores) <= 2 / 61 + 1e-9  # RRF upper bound with k = 60
