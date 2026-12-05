"""Handbook reader and search endpoints (HANDOFF.md, section 6.1-6.3 and the Cmd+K search)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.services.retrieval import hybrid_search, keyword_search

router = APIRouter(prefix="/api", tags=["laws"])


class LawSummary(BaseModel):
    id: str
    slug: str
    code_number: str
    title: str
    category: str
    summary: str | None
    provision_count: int


class LawHeader(BaseModel):
    id: str
    slug: str
    code_number: str
    title: str
    category: str
    summary: str | None


class ProvisionNode(BaseModel):
    id: str
    parent_heading: str | None
    section_number: str
    section_title: str | None
    anchor_id: str
    content: str


class LawDetail(BaseModel):
    law: LawHeader
    provisions: list[ProvisionNode]


class ProvisionDetail(BaseModel):
    id: str
    law_slug: str
    law_title: str
    code_number: str
    parent_heading: str | None
    section_number: str
    section_title: str | None
    anchor_id: str
    content: str
    plain_summary: str | None
    prev_anchor_id: str | None
    next_anchor_id: str | None


class SearchHit(BaseModel):
    provision_id: str
    law_slug: str
    code_number: str
    law_title: str
    section_number: str
    section_title: str | None
    anchor_id: str
    snippet: str


class SearchResponse(BaseModel):
    laws: list[LawSummary]
    provisions: list[SearchHit]


@router.get("/laws", response_model=list[LawSummary])
async def list_laws(
    category: str | None = Query(default=None, max_length=80),
    q: str | None = Query(default=None, max_length=200),
    session: AsyncSession = Depends(get_session),
) -> list[LawSummary]:
    stmt = (
        select(
            text("laws.id::text"),
            text("laws.slug"),
            text("laws.code_number"),
            text("laws.title"),
            text("laws.category"),
            text("laws.summary"),
            func.count(text("law_provisions.id")).label("provision_count"),
        )
        .select_from(text("laws LEFT JOIN law_provisions ON law_provisions.law_id = laws.id"))
        .group_by(text("laws.id"))
        .order_by(text("laws.category"), text("laws.title"))
    )
    if category:
        stmt = stmt.where(text("laws.category = :category").bindparams(category=category))
    if q:
        stmt = stmt.where(
            text("(laws.title ILIKE :pat OR laws.code_number ILIKE :pat OR laws.slug ILIKE :pat)").bindparams(
                pat=f"%{q.strip()}%"
            )
        )
    rows = (await session.execute(stmt)).all()
    return [
        LawSummary(
            id=r[0], slug=r[1], code_number=r[2], title=r[3], category=r[4], summary=r[5], provision_count=r[6]
        )
        for r in rows
    ]


@router.get("/laws/{slug}", response_model=LawDetail)
async def get_law(slug: str, session: AsyncSession = Depends(get_session)) -> LawDetail:
    law = (
        await session.execute(
            text("SELECT id::text, slug, code_number, title, category, summary FROM laws WHERE slug = :slug"),
            {"slug": slug},
        )
    ).one_or_none()
    if law is None:
        raise HTTPException(status_code=404, detail="Law not found")

    rows = (
        await session.execute(
            text(
                """SELECT p.id::text, p.parent_heading, p.section_number, p.section_title, p.anchor_id, p.content
                   FROM law_provisions p JOIN laws l ON l.id = p.law_id
                   WHERE l.slug = :slug ORDER BY p.sort_order"""
            ),
            {"slug": slug},
        )
    ).all()
    return LawDetail(
        law=LawHeader(
            id=law[0], slug=law[1], code_number=law[2], title=law[3], category=law[4], summary=law[5]
        ),
        provisions=[
            ProvisionNode(
                id=r[0], parent_heading=r[1], section_number=r[2], section_title=r[3], anchor_id=r[4], content=r[5]
            )
            for r in rows
        ],
    )


@router.get("/provisions/{law_slug}/{anchor_id}", response_model=ProvisionDetail)
async def get_provision(
    law_slug: str, anchor_id: str, session: AsyncSession = Depends(get_session)
) -> ProvisionDetail:
    """One provision, with its neighbours for prev / next navigation in the citation drawer."""
    row = (
        await session.execute(
            text(
                """SELECT p.id::text, l.slug, l.title, l.code_number, p.parent_heading, p.section_number,
                          p.section_title, p.anchor_id, p.content, p.plain_summary, p.sort_order, p.law_id::text
                   FROM law_provisions p JOIN laws l ON l.id = p.law_id
                   WHERE l.slug = :slug AND p.anchor_id = :anchor"""
            ),
            {"slug": law_slug, "anchor": anchor_id},
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Provision not found")

    neighbours = (
        await session.execute(
            text(
                """SELECT
                       (SELECT anchor_id FROM law_provisions WHERE law_id = :law_id AND sort_order < :order
                        ORDER BY sort_order DESC LIMIT 1) AS prev_anchor,
                       (SELECT anchor_id FROM law_provisions WHERE law_id = :law_id AND sort_order > :order
                        ORDER BY sort_order ASC LIMIT 1) AS next_anchor"""
            ),
            {"law_id": row[11], "order": row[10]},
        )
    ).one()
    return ProvisionDetail(
        id=row[0],
        law_slug=row[1],
        law_title=row[2],
        code_number=row[3],
        parent_heading=row[4],
        section_number=row[5],
        section_title=row[6],
        anchor_id=row[7],
        content=row[8],
        plain_summary=row[9],
        prev_anchor_id=neighbours[0],
        next_anchor_id=neighbours[1],
    )


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(min_length=1, max_length=200),
    mode: Literal["keyword", "hybrid"] = "keyword",
    law_slug: str | None = Query(default=None, max_length=120),
    session: AsyncSession = Depends(get_session),
) -> SearchResponse:
    """Cmd+K search. "keyword" is instant (full-text). "hybrid" adds semantic matches (loads the model once)."""
    if mode == "hybrid":
        hits = await hybrid_search(session, q, law_slug=law_slug, limit=20)
    else:
        hits = await keyword_search(session, q, law_slug=law_slug, limit=20)

    law_rows = await list_laws(q=q, category=None, session=session)
    return SearchResponse(
        laws=law_rows[:10],
        provisions=[
            SearchHit(
                provision_id=h.provision_id,
                law_slug=h.law_slug,
                code_number=h.code_number,
                law_title=h.law_title,
                section_number=h.section_number,
                section_title=h.section_title,
                anchor_id=h.anchor_id,
                snippet=h.content[:240],
            )
            for h in hits
        ],
    )
