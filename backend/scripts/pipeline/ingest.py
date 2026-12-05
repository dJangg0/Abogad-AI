"""Turn catalog entries into parsed law records, ready to write to the database."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from scripts.pipeline.catalog import MVP_LAWS, LawSpec
from scripts.pipeline.parse import Provision, parse_law_text
from scripts.pipeline.sources import read_consolidated, read_law_text, read_repacts
from scripts.pipeline.summaries import attach_summaries, parse_enacted_date


@dataclass
class ProvisionRecord:
    provision: Provision
    section_number: str  # "Section 11", "Article 248" (no "(part n)" suffix)
    parent_heading: str | None
    anchor_id: str  # stable deep-link id, unique within a law: "sec-11", "art-248", "sec-11-p2"
    embedding_text: str  # contextualized text used for embedding and full-text search
    plain_summary: str | None


@dataclass
class LawRecord:
    spec: LawSpec
    law_summary: str | None
    date_enacted: date | None
    provisions: list[ProvisionRecord] = field(default_factory=list)

    @property
    def summarized_count(self) -> int:
        return sum(1 for p in self.provisions if p.plain_summary)


_PART_RE = re.compile(r"\s*\(part (\d+) of \d+\)$")


def _base_section(label: str) -> tuple[str, int | None]:
    """"Section 3 (part 2 of 4)" -> ("Section 3", 2). Other labels -> (label, None)."""
    m = _PART_RE.search(label)
    if not m:
        return label, None
    return label[: m.start()], int(m.group(1))


def _anchor(section: str) -> str:
    if section == "Preamble":
        return "preamble"
    kind, _, num = section.partition(" ")
    prefix = "sec" if kind == "Section" else "art" if kind == "Article" else re.sub(r"\W+", "-", kind.lower())
    return f"{prefix}-{num.lower()}" if num else prefix


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _embedding_text(spec: LawSpec, section: str, title: str | None, parent: str | None, content: str) -> str:
    segments = [f"Statute: {spec.code_number} - {spec.title}", f"Category: {spec.category}"]
    if parent:
        segments.append(parent)
    segments.append(f"{section}: {title}" if title else section)
    return f"[{' | '.join(segments)}]\n{content}"


def build_law(spec: LawSpec, repacts: dict[str, dict], consolidated: dict[str, dict]) -> LawRecord:
    text = read_law_text(spec, repacts, consolidated)
    provisions = parse_law_text(text)

    law_summary = None
    enacted = None
    sections_json = None
    if spec.source == "repacts":
        row = repacts[spec.basename]
        law_summary = (row.get("summary") or "").strip() or None
        enacted = parse_enacted_date(row.get("date_enacted"))
        sections_json = row.get("sections")

    summaries = attach_summaries(provisions, sections_json)
    # A base anchor is "repeated" when it names more than one distinct section (different number or
    # heading). Parts of one split section share the same number and heading, so they do not count.
    groups: dict[str, set[tuple[str, str | None]]] = {}
    for p in provisions:
        section, _ = _base_section(p.label)
        groups.setdefault(_anchor(section), set()).add((section, " > ".join(p.hierarchy) or None))
    repeated = {anchor for anchor, members in groups.items() if len(members) > 1}

    used: set[str] = set()
    records: list[ProvisionRecord] = []
    for index, provision in enumerate(provisions):
        section, part = _base_section(provision.label)
        parent = " > ".join(provision.hierarchy) or None
        anchor = _anchor(section)
        if anchor in repeated and provision.hierarchy:
            # The same number repeats in this law (the Constitution restarts numbering per article),
            # so scope it by its top-level heading: "article-iii-sec-1".
            scope = _slug(provision.hierarchy[0].split(":")[0])
            anchor = f"{scope}-{anchor}"
        if part is not None:
            anchor = f"{anchor}-p{part}"
        # Guard against any remaining collision.
        candidate, n = anchor, 2
        while candidate in used:
            candidate, n = f"{anchor}-{n}", n + 1
        anchor = candidate
        used.add(anchor)

        records.append(
            ProvisionRecord(
                provision=provision,
                section_number=section,
                parent_heading=parent,
                anchor_id=anchor,
                embedding_text=_embedding_text(spec, section, provision.title, parent, provision.content),
                plain_summary=summaries.get(index),
            )
        )

    return LawRecord(spec=spec, law_summary=law_summary, date_enacted=enacted, provisions=records)


def build_corpus(specs: tuple[LawSpec, ...] = MVP_LAWS) -> list[LawRecord]:
    repacts_names = {s.basename for s in specs if s.source == "repacts" and s.basename}
    consolidated_names = {s.basename for s in specs if s.source == "consolidated" and s.basename}
    repacts = read_repacts(repacts_names) if repacts_names else {}
    consolidated = read_consolidated(consolidated_names) if consolidated_names else {}

    missing = [
        s.slug
        for s in specs
        if (s.source == "repacts" and s.basename not in repacts)
        or (s.source == "consolidated" and s.basename not in consolidated)
    ]
    if missing:
        raise RuntimeError(f"Source rows not found for: {', '.join(missing)}")

    return [build_law(spec, repacts, consolidated) for spec in specs]
