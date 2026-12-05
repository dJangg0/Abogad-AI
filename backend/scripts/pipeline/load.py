"""Write parsed laws into PostgreSQL. Safe to re-run: each law is replaced in one transaction."""

from __future__ import annotations

import psycopg

from scripts.pipeline.ingest import LawRecord

UPSERT_LAW = """
INSERT INTO laws (slug, code_number, title, category, date_enacted, summary, metadata)
VALUES (%(slug)s, %(code_number)s, %(title)s, %(category)s, %(date_enacted)s, %(summary)s, %(metadata)s)
ON CONFLICT (slug) DO UPDATE SET
    code_number = EXCLUDED.code_number,
    title = EXCLUDED.title,
    category = EXCLUDED.category,
    date_enacted = EXCLUDED.date_enacted,
    summary = EXCLUDED.summary,
    metadata = EXCLUDED.metadata
RETURNING id
"""

INSERT_PROVISION = """
INSERT INTO law_provisions
    (law_id, parent_heading, section_number, section_title, anchor_id, sort_order,
     content, embedding_text, plain_summary)
VALUES (%(law_id)s, %(parent_heading)s, %(section_number)s, %(section_title)s, %(anchor_id)s,
        %(sort_order)s, %(content)s, %(embedding_text)s, %(plain_summary)s)
"""


def write_law(conn: psycopg.Connection, record: LawRecord) -> int:
    """Insert or update one law and replace its provisions. Returns the number of provisions written."""
    spec = record.spec
    with conn.transaction():
        law_id = conn.execute(
            UPSERT_LAW,
            {
                "slug": spec.slug,
                "code_number": spec.code_number,
                "title": spec.title,
                "category": spec.category,
                "date_enacted": record.date_enacted,
                "summary": record.law_summary,
                "metadata": psycopg.types.json.Jsonb({"source": spec.source}),
            },
        ).fetchone()[0]

        conn.execute("DELETE FROM law_provisions WHERE law_id = %s", (law_id,))

        rows = [
            {
                "law_id": law_id,
                "parent_heading": item.parent_heading,
                "section_number": item.section_number,
                "section_title": item.provision.title,
                "anchor_id": item.anchor_id,
                "sort_order": order,
                "content": item.provision.content,
                "embedding_text": item.embedding_text,
                "plain_summary": item.plain_summary,
            }
            for order, item in enumerate(record.provisions, start=1)
        ]
        if rows:
            with conn.cursor() as cur:
                cur.executemany(INSERT_PROVISION, rows)
    return len(rows)
