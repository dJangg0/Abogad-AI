"""Check that the parser did not silently drop provisions.

The audit counts provision markers in the raw text ("**Article 14.**", "Section 4.")
and compares the counts with the labels the parser produced. Markers in the middle
of a sentence that are not provision starts (e.g. "in Article 35 (2)") are ignored.
A count mismatch usually means a marker the parser does not recognise. The Family Code
in the BetterGov.PH dataset is missing some articles at the source, so the audit
reports those too. Compare them against the official text before relying on them.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from scripts.pipeline.parse import _BOLD_SUBSECTION_RE, normalize_text, parse_law_text

# A provision marker starts a line (after normalize_text has split mid-line markers).
_RAW_MARKER_RE = re.compile(
    r"^[ \t*_]*(?P<kind>Section|SECTION|Sec\.|Article|ARTICLE|Art\.)\s+"
    r"(?P<num>\d+[A-Za-z]?)\b",
    re.MULTILINE,
)
_BASE_LABEL_RE = re.compile(r"^(Section|Article) (\S+?)(?: \(part .*\))?$")


@dataclass
class AuditResult:
    raw_markers: int
    parsed: int
    missing: list[str] = field(default_factory=list)
    stray: int = 0  # provision markers still in the middle of a line after normalisation


def _normalize_raw(match: re.Match[str]) -> str:
    word = "Section" if match.group("kind").lower().startswith("sec") else "Article"
    return f"{word} {match.group('num')}"


def _normalize_label(label: str) -> str | None:
    m = _BASE_LABEL_RE.match(label)
    return f"{m.group(1)} {m.group(2)}" if m else None


def _raw_markers(text: str) -> list[str]:
    text = normalize_text(text)
    labels = []
    for m in _RAW_MARKER_RE.finditer(text):
        line_end = text.find("\n", m.start())
        line = text[m.start(): line_end if line_end != -1 else len(text)]
        if _BOLD_SUBSECTION_RE.match(line):
            continue  # organising subheading, not a provision
        labels.append(_normalize_raw(m))
    return labels


def audit_law(text: str) -> AuditResult:
    raw = Counter(_raw_markers(text))
    parsed_labels = Counter()
    for provision in parse_law_text(text):
        base = _normalize_label(provision.label)
        if base:
            parsed_labels[base] += 1

    missing = sorted(
        (f"{label} (x{count - parsed_labels.get(label, 0)})" if count - parsed_labels.get(label, 0) > 1
         else label)
        for label, count in raw.items()
        if count > parsed_labels.get(label, 0)
    )
    return AuditResult(
        raw_markers=sum(raw.values()),
        parsed=sum(parsed_labels.values()),
        missing=missing,
        stray=_count_stray(text),
    )


_STRAY_RE = re.compile(r"(?<=\S)[ \t]*\*\*(?:Section|SECTION|Article|ARTICLE)\s+\d+[A-Za-z]?\.?[ \t]*\*\*")


def _count_stray(text: str) -> int:
    """Bold provision markers that are still mid-line after normalisation: the splitter missed them."""
    return len(_STRAY_RE.findall(normalize_text(text)))
