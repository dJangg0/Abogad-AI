"""Hybrid search: pgvector cosine similarity + PostgreSQL full-text, fused with Reciprocal Rank Fusion.

Pure vector search misses exact statute numbers ("Article 308", "RA 9262"); pure keyword search misses
situational questions. RRF (k = 60) combines the two rankings (HANDOFF.md, section 5A).
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.embeddings import embed_query, vector_literal

RRF_K = 60
CANDIDATES = 25

HYBRID_SQL = text(
    """
WITH semantic_search AS (
    SELECT id, RANK() OVER (ORDER BY embedding <=> CAST(:query_embedding AS vector)) AS rank
    FROM law_provisions
    WHERE embedding IS NOT NULL
      AND (CAST(:law_slug AS text) IS NULL OR law_id = (SELECT id FROM laws WHERE slug = :law_slug))
    ORDER BY embedding <=> CAST(:query_embedding AS vector)
    LIMIT :candidates
),
keyword_search AS (
    SELECT id, RANK() OVER (ORDER BY ts_rank_cd(fts, websearch_to_tsquery('english', :query_text)) DESC) AS rank
    FROM law_provisions
    WHERE fts @@ websearch_to_tsquery('english', :query_text)
      AND (CAST(:law_slug AS text) IS NULL OR law_id = (SELECT id FROM laws WHERE slug = :law_slug))
    ORDER BY ts_rank_cd(fts, websearch_to_tsquery('english', :query_text)) DESC
    LIMIT :candidates
)
SELECT
    p.id AS provision_id,
    l.slug AS law_slug,
    l.code_number,
    l.title AS law_title,
    p.section_number,
    p.section_title,
    p.anchor_id,
    p.content,
    COALESCE(1.0 / (:rrf_k + s.rank), 0.0) + COALESCE(1.0 / (:rrf_k + k.rank), 0.0) AS rrf_score
FROM law_provisions p
JOIN laws l ON l.id = p.law_id
LEFT JOIN semantic_search s ON s.id = p.id
LEFT JOIN keyword_search k ON k.id = p.id
WHERE s.id IS NOT NULL OR k.id IS NOT NULL
ORDER BY rrf_score DESC
LIMIT :limit
"""
)

KEYWORD_SQL = text(
    """
SELECT
    p.id AS provision_id,
    l.slug AS law_slug,
    l.code_number,
    l.title AS law_title,
    p.section_number,
    p.section_title,
    p.anchor_id,
    p.content,
    ts_rank_cd(p.fts, websearch_to_tsquery('english', :query_text)) AS rrf_score
FROM law_provisions p
JOIN laws l ON l.id = p.law_id
WHERE p.fts @@ websearch_to_tsquery('english', :query_text)
  AND (CAST(:law_slug AS text) IS NULL OR l.slug = :law_slug)
ORDER BY rrf_score DESC
LIMIT :limit
"""
)


@dataclass(frozen=True)
class Hit:
    provision_id: str
    law_slug: str
    code_number: str
    law_title: str
    section_number: str
    section_title: str | None
    anchor_id: str
    content: str
    score: float

    @property
    def label(self) -> str:
        return f"{self.code_number}, {self.section_number}"


def _row_to_hit(row) -> Hit:
    return Hit(
        provision_id=str(row.provision_id),
        law_slug=row.law_slug,
        code_number=row.code_number,
        law_title=row.law_title,
        section_number=row.section_number,
        section_title=row.section_title,
        anchor_id=row.anchor_id,
        content=row.content,
        score=float(row.rrf_score),
    )


async def hybrid_search(
    session: AsyncSession,
    query: str,
    *,
    law_slug: str | None = None,
    limit: int = 8,
) -> list[Hit]:
    """Top `limit` provisions for a free-text question. Used by /api/chat and /api/search."""
    query = query.strip()
    if not query:
        return []
    embedding = vector_literal(await embed_query(query))
    result = await session.execute(
        HYBRID_SQL,
        {
            "query_text": query,
            "query_embedding": embedding,
            "law_slug": law_slug,
            "candidates": CANDIDATES,
            "rrf_k": RRF_K,
            "limit": limit,
        },
    )
    return [_row_to_hit(r) for r in result]


async def keyword_search(
    session: AsyncSession,
    query: str,
    *,
    law_slug: str | None = None,
    limit: int = 20,
) -> list[Hit]:
    """Full-text only. Fast, no model needed. Used by the Cmd+K quick search by default."""
    query = query.strip()
    if not query:
        return []
    result = await session.execute(
        KEYWORD_SQL, {"query_text": query, "law_slug": law_slug, "limit": limit}
    )
    return [_row_to_hit(r) for r in result]
