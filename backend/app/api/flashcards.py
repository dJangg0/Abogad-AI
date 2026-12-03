"""Flashcard endpoints (HANDOFF.md, section 6.5-6.6).

Sampling is done in Python on the matching ids (random.sample), not with ORDER BY RANDOM().
"""

from __future__ import annotations

import random
from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session

router = APIRouter(prefix="/api/flashcards", tags=["flashcards"])


class CountRow(BaseModel):
    category: str
    difficulty: str
    count: int


class FlashcardsMeta(BaseModel):
    categories: list[str]
    difficulties: list[str]
    total_available: int
    counts: list[CountRow]


class Flashcard(BaseModel):
    id: str
    category: str
    difficulty: str
    question: str
    answer: str
    legal_basis: str
    law_slug: str
    anchor_id: str | None


@router.get("/meta", response_model=FlashcardsMeta)
async def meta(session: AsyncSession = Depends(get_session)) -> FlashcardsMeta:
    rows = (
        await session.execute(
            text("SELECT category, difficulty, count(*) FROM flashcards GROUP BY category, difficulty ORDER BY 1, 2")
        )
    ).all()
    counts = [CountRow(category=r[0], difficulty=r[1], count=r[2]) for r in rows]
    return FlashcardsMeta(
        categories=sorted({c.category for c in counts}),
        difficulties=["basic", "bar-level"],
        total_available=sum(c.count for c in counts),
        counts=counts,
    )


@router.get("/session", response_model=list[Flashcard])
async def session_cards(
    categories: str | None = Query(default=None, max_length=500, description="Comma-separated categories"),
    difficulty: Literal["all", "basic", "bar-level"] = "all",
    count: int = Query(default=15, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
) -> list[Flashcard]:
    where = ["TRUE"]
    params: dict = {}
    category_list = [c.strip() for c in (categories or "").split(",") if c.strip()]
    if category_list:
        where.append("category = ANY(:categories)")
        params["categories"] = category_list
    if difficulty != "all":
        where.append("difficulty = :difficulty")
        params["difficulty"] = difficulty

    ids = [
        str(r[0])
        for r in (await session.execute(text(f"SELECT id FROM flashcards WHERE {' AND '.join(where)}"), params)).all()
    ]
    if not ids:
        return []
    sampled = random.sample(ids, min(count, len(ids)))

    rows = (
        await session.execute(
            text(
                """SELECT f.id::text, f.category, f.difficulty, f.question, f.answer, f.legal_basis,
                          l.slug, p.anchor_id
                   FROM flashcards f
                   JOIN laws l ON l.id = f.law_id
                   LEFT JOIN law_provisions p ON p.id = f.provision_id
                   WHERE f.id = ANY(CAST(:ids AS uuid[]))"""
            ),
            {"ids": sampled},
        )
    ).all()
    by_id = {r[0]: r for r in rows}
    return [
        Flashcard(
            id=r[0], category=r[1], difficulty=r[2], question=r[3], answer=r[4],
            legal_basis=r[5], law_slug=r[6], anchor_id=r[7],
        )
        for r in (by_id[i] for i in sampled)
    ]
