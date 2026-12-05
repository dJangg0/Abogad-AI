"""Attach the dataset's plain-English section summaries to parsed provisions.

repacts_with_summary.parquet stores a JSON list in `sections`, for example:
    [{"title": "Section 11. General Data Privacy Principles", "summary": "..."}]
We match each entry to a provision by its label ("Section 11" / "Article 248").
"""

from __future__ import annotations

import json
from datetime import date, datetime

from scripts.pipeline.parse import Provision, provision_key


def parse_section_summaries(raw: str | None) -> dict[tuple[str, str], str]:
    """Map ("section", "11") -> summary text. Tolerates empty or malformed JSON."""
    if not raw:
        return {}
    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    out: dict[tuple[str, str], str] = {}
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        key = provision_key(str(item.get("title", "")))
        summary = str(item.get("summary", "")).strip()
        if key and summary and key not in out:
            out[key] = summary
    return out


def attach_summaries(provisions: list[Provision], sections_json: str | None) -> dict[int, str]:
    """Return {provision index: summary}. Only the first part of a split provision gets a summary."""
    lookup = parse_section_summaries(sections_json)
    attached: dict[int, str] = {}
    for index, provision in enumerate(provisions):
        if "(part " in provision.label and "(part 1 of" not in provision.label:
            continue
        key = provision_key(provision.label)
        if key and key in lookup:
            attached[index] = lookup[key]
    return attached


def parse_enacted_date(raw: str | None) -> date | None:
    """Parse dates such as "September 2, 1946". Returns None when the format is unknown."""
    if not raw:
        return None
    for fmt in ("%B %d, %Y", "%b %d, %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    return None
