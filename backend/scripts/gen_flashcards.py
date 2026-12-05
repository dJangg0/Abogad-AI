"""Batch flashcard generator (HANDOFF.md, section 5C). Run offline; needs GEMINI_API_KEY.

For each substantive provision it asks Gemini for one basic card (a direct rule, prescriptive period,
or penalty) and one bar-level card (a short situational hypothetical). Gemini must answer with JSON that
matches FlashcardBatch. Each card is validated before insert: its legal_basis must name the parent law's
code_number and the provision's section_number, or the card is dropped.

    uv run python -m scripts.gen_flashcards --per-law 20 --dry-run
    uv run python -m scripts.gen_flashcards --per-law 20           # writes to the database
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from typing import Literal

import psycopg
from pydantic import BaseModel, Field

from app.config import get_settings

DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5442/abogad_ai"
MIN_PROVISION_CHARS = 200  # skip stubs such as "Repealed."


class Card(BaseModel):
    question: str = Field(min_length=10, max_length=600)
    answer: str = Field(min_length=5, max_length=800)
    legal_basis: str = Field(min_length=3, max_length=160)
    difficulty: Literal["basic", "bar-level"]


class FlashcardBatch(BaseModel):
    cards: list[Card] = Field(min_length=1, max_length=4)


def validate_card(card: Card, code_number: str, section_number: str) -> str | None:
    """Return None if the card is acceptable, otherwise the reason it was rejected."""
    basis = card.legal_basis.lower()
    if code_number.lower() not in basis:
        return f"legal_basis does not name {code_number!r}"
    if section_number.lower() not in basis:
        return f"legal_basis does not name {section_number!r}"
    return None


def build_prompt(code_number: str, title: str, section_number: str, section_title: str | None, content: str) -> str:
    heading = f"{section_number}" + (f" ({section_title})" if section_title else "")
    return f"""Write study flashcards for Philippine law students and first-time learners.

Source: {code_number} - {title}
Provision: {heading}
Text:
{content}

Return exactly two cards:
1. difficulty "basic": a direct rule, a prescriptive period, or a penalty lookup.
2. difficulty "bar-level": a short situational hypothetical that applies the provision.

Rules:
- Use only the text above. Do not add outside law.
- legal_basis must name the statute and the provision, for example "{code_number}, {section_number}".
- Keep questions and answers in plain English.
"""


async def generate(client, prompt: str) -> FlashcardBatch:
    from google.genai import types

    response = await client.aio.models.generate_content(
        model=get_settings().gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=FlashcardBatch,
            temperature=0.4,
        ),
    )
    return FlashcardBatch.model_validate_json(response.text)


def _select_provisions(conn: psycopg.Connection, per_law: int, slugs: list[str] | None):
    sql = """
        SELECT l.id, l.slug, l.code_number, l.title, l.category, p.id, p.section_number, p.section_title, p.content
        FROM law_provisions p JOIN laws l ON l.id = p.law_id
        WHERE length(p.content) >= %(min)s
          AND (%(slugs)s::text[] IS NULL OR l.slug = ANY(%(slugs)s))
        ORDER BY l.slug, p.sort_order
    """
    rows = conn.execute(sql, {"min": MIN_PROVISION_CHARS, "slugs": slugs}).fetchall()
    taken: dict[str, int] = {}
    chosen = []
    for row in rows:
        if taken.get(row[1], 0) >= per_law:
            continue
        taken[row[1]] = taken.get(row[1], 0) + 1
        chosen.append(row)
    return chosen


async def run(database_url: str, per_law: int, slugs: list[str] | None, dry_run: bool) -> int:
    from google import genai

    api_key = get_settings().gemini_api_key
    if not api_key:
        print("GEMINI_API_KEY is not set; nothing to do.", file=sys.stderr)
        return 2

    client = genai.Client(api_key=api_key)
    inserted = rejected = 0
    with psycopg.connect(database_url) as conn:
        for law_id, slug, code, title, category, prov_id, section, sec_title, content in _select_provisions(
            conn, per_law, slugs
        ):
            prompt = build_prompt(code, title, section, sec_title, content)
            try:
                batch = await generate(client, prompt)
            except Exception as exc:  # keep going; one bad response should not stop the run
                print(f"skip {slug} {section}: {type(exc).__name__}", file=sys.stderr)
                continue
            for card in batch.cards:
                reason = validate_card(card, code, section)
                if reason:
                    rejected += 1
                    print(f"reject {slug} {section}: {reason}", file=sys.stderr)
                    continue
                if dry_run:
                    print(f"[{card.difficulty}] {card.question}  ->  {card.legal_basis}")
                else:
                    conn.execute(
                        """INSERT INTO flashcards (law_id, provision_id, category, difficulty, question, answer, legal_basis)
                           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                        (law_id, prov_id, category, card.difficulty, card.question, card.answer, card.legal_basis),
                    )
                inserted += 1
            if not dry_run:
                conn.commit()
    print(f"{'would insert' if dry_run else 'inserted'} {inserted} cards; rejected {rejected}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--per-law", type=int, default=20, help="provisions to process per law")
    parser.add_argument("--only", help="comma-separated slugs")
    parser.add_argument("--dry-run", action="store_true", help="print cards instead of writing them")
    parser.add_argument("--database-url", default=os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL).replace(
        "postgresql+asyncpg://", "postgresql://"))
    args = parser.parse_args(argv)
    slugs = [s.strip() for s in args.only.split(",")] if args.only else None
    return asyncio.run(run(args.database_url, args.per_law, slugs, args.dry_run))


if __name__ == "__main__":
    sys.exit(main())
