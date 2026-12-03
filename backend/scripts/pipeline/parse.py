"""Split a Philippine law's markdown text into provisions (articles / sections).

Design (from the handoff, section 3):
- The unit of chunking is one Article or Section. Only split further when a
  provision is too long (~800 tokens).
- Keep the hierarchy (Book > Title > Chapter ...) as a path for every provision,
  so chunks never lose their parent headings.

The source text is loosely formatted: headings and provisions sometimes share a
line, bold/italic markers are scattered, and some headings put their name on the
next line. The parser is deliberately tolerant and is covered by tests in data/tests.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Roughly 800 tokens at ~4 characters per token.
MAX_PROVISION_CHARS = 3200

_MAX_HEADING_LINE = 150

# Provision markers at the start of a line: "Section 11.", "Article 248.", "Art. 3".
_PROVISION_RE = re.compile(
    r"^[\s*_]*(?P<kind>Section|SECTION|Sec\.|Article|ARTICLE|Art\.)\s+(?P<num>\d+[A-Za-z]?)\b",
)
# Constitution-style top-level article headings use Roman numerals: "ARTICLE III".
_ROMAN_ARTICLE_RE = re.compile(r"^[\s*_]*ARTICLE\s+(?P<num>[IVXLC]+)\b(?P<rest>.*)$")
# Structural headings. Upper case is always accepted; title case needs a numeral so
# ordinary sentences such as "Part of the ..." are not mistaken for headings.
_HEADING_RE = re.compile(
    r"^[\s*_]*(?P<kind>PRELIMINARY TITLE|BOOK|PART|TITLE|CHAPTER|Book|Part|Title|Chapter)"
    r"(?:\s+(?P<num>[IVXLC]+|\d+))?\b(?P<rest>.*)$",
)
_PREAMBLE_RE = re.compile(r"^[\s*_]*PREAMBLE\b", re.IGNORECASE)

# Hierarchy level for each heading kind. Lower numbers are higher in the tree.
_LEVEL = {
    "book": 0,
    "part": 1,
    "article": 1,  # Roman-numeral articles (Constitution)
    "preliminary title": 2,
    "title": 2,
    "chapter": 3,
}
_SUBHEADING_LEVEL = 4


@dataclass
class Provision:
    label: str  # e.g. "Section 11" or "Article 248"
    title: str | None  # e.g. "General Data Privacy Principles"
    content: str  # plain text, paragraphs separated by blank lines
    hierarchy: list[str] = field(default_factory=list)  # ["Chapter III: Processing ..."]

    @property
    def hierarchy_path(self) -> str:
        return " > ".join([*self.hierarchy, self.label])


@dataclass
class _Heading:
    level: int
    name: str  # e.g. "Chapter III: Processing of Personal Information"
    awaiting_name: bool = False  # the name may be on the following line


_UNDERSCORE_EMPHASIS_RE = re.compile(r"(?<![\w])_([^_\n]{1,200}?)_(?![\w])")


def _clean_inline(text: str) -> str:
    """Remove markdown emphasis and escape markers, then tidy whitespace."""
    # "*Commission*shall" -> "Commission shall": emphasis between two words should keep a space.
    text = re.sub(r"(?<=\w)\*+(?=\w)", " ", text)
    text = text.replace("**", "").replace("__", "").replace("*", "")
    text = _UNDERSCORE_EMPHASIS_RE.sub(r"\1", text)
    text = re.sub(r"\\([.()\[\]\-])", r"\1", text)  # markdown escapes such as "1\."
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _normalize_body(lines: list[str]) -> str:
    """Join wrapped lines into paragraphs and drop empty ones."""
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines:
        if line.strip():
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    cleaned = [_clean_inline(p) for p in paragraphs]
    return "\n\n".join(p for p in cleaned if p)


# Titles in the Revised Penal Code style: "_Murder._ -Any person..." or "Murder. -Any person...".
_DASH_TITLE_RE = re.compile(r"^[\s.:*_]*([^.\n*_]{2,80}?)[_*]*\.[_*]*\s*[-\u2013\u2014]\s*")


def _extract_title(raw_after_label: str) -> tuple[str | None, str]:
    """Pull a section title out of the text after its label.

    "Section 11. *General Data Privacy Principles.* The processing..." ->
    ("General Data Privacy Principles", " The processing...")
    "Article 248. _Murder._ -Any person..." -> ("Murder", "Any person...")
    """
    m = re.match(r"^[\s.:\-*]*\*([^*\n]{2,150}?)\.?\*", raw_after_label)
    if m:
        title = _clean_inline(m.group(1)).rstrip(".:- ").strip()
        if title:
            return title, raw_after_label[m.end():]

    m = _DASH_TITLE_RE.match(raw_after_label)
    if m:
        title = _clean_inline(m.group(1)).strip(" .:")
        if title:
            return title, raw_after_label[m.end():]

    return None, raw_after_label


_SMALL_WORDS = {"of", "and", "or", "the", "a", "an", "in", "on", "to", "for", "by", "with", "under"}


def _title_case(text: str) -> str:
    """Title-case an all-caps heading, keeping small words lower case (except at the start)."""
    out = []
    for i, w in enumerate(text.lower().split()):
        out.append(w if (i > 0 and w in _SMALL_WORDS) else w[:1].upper() + w[1:])
    return " ".join(out)


def _compose_name(label: str, rest: str) -> str:
    rest = _clean_inline(rest).strip(" .:-–—")
    if not rest:
        return label
    return f"{label}: {_title_case(rest) if rest.isupper() else rest}"


def _split_long(provision: Provision) -> list[Provision]:
    """Split a provision longer than MAX_PROVISION_CHARS on paragraph, then sentence, boundaries."""
    if len(provision.content) <= MAX_PROVISION_CHARS:
        return [provision]

    pieces: list[str] = []
    buf = ""
    for para in provision.content.split("\n\n"):
        units = [para] if len(para) <= MAX_PROVISION_CHARS else re.split(r"(?<=[.;])\s+", para)
        for unit in units:
            candidate = f"{buf}\n\n{unit}" if buf else unit
            if len(candidate) > MAX_PROVISION_CHARS and buf:
                pieces.append(buf)
                buf = unit
            else:
                buf = candidate
    if buf:
        pieces.append(buf)

    if len(pieces) == 1:
        return [provision]
    return [
        Provision(
            label=f"{provision.label} (part {i} of {len(pieces)})",
            title=provision.title,
            content=piece,
            hierarchy=list(provision.hierarchy),
        )
        for i, piece in enumerate(pieces, start=1)
    ]


# Markers that sit mid-line in the source. They are moved onto their own line before parsing:
#   "...the Act. **Section 5.** *Protection...*"   (bold)
#   "...the Act. **Article 10. *Injurious...*** -"  (bold with italic title inside)
#   "...the Act. ARTICLE 1199. A person..."         (uppercase, Civil Code)
_INLINE_MARKER_RE = re.compile(
    r"(?<=[^\n])[ \t]*(?=\*\*(?:Section|SECTION|Article|ARTICLE|Sec\.|Art\.|Chapter|CHAPTER|Book|BOOK|Title|TITLE|Part|PART)\s+[A-Za-z0-9]"
    r"|(?<=\S)[ \t]+(?=ARTICLE\s+\d+\.\s))"
)
# A bold line with a title inside it and no body, e.g. "**Section 1. General Provisions**".
# These are organising subheadings in some codes, not provisions.
_BOLD_SUBSECTION_RE = re.compile(
    r"^[\s*_]*\*\*(?P<kind>Section|SECTION)\s+(?P<num>\d+[A-Za-z]?)\.?\s+(?P<title>[^*\n]{2,120}?)\s*\*\*\s*$"
)
# Signature block that follows the last provision of a law.
_SIGNATURE_RE = re.compile(r"^\s*[\s*|]*(Approved\s*[:,]|\(Sgd\.?\)|Certified\s*:)")
_SIGNATURE_INLINE_RE = re.compile(
    r"\s*[|*]*\s*(Approved\s*[:,]|\(Sgd\.?\)|Speaker of the House|President of the Senate)"
)


def normalize_text(text: str) -> str:
    """Put every provision and heading marker at the start of its own line."""
    return _INLINE_MARKER_RE.sub("\n\n", text)


def parse_law_text(text: str) -> list[Provision]:
    """Return the provisions of one law, in document order."""
    text = normalize_text(text)
    provisions: list[Provision] = []
    stack: list[_Heading] = []

    current_label: str | None = None
    current_title: str | None = None
    current_hierarchy: list[str] = []
    current_lines: list[str] = []

    def finish() -> None:
        nonlocal current_label, current_title, current_lines
        if current_label is not None:
            content = _normalize_body(current_lines)
            if content:
                provisions.extend(
                    _split_long(
                        Provision(
                            label=current_label,
                            title=current_title,
                            content=content,
                            hierarchy=list(current_hierarchy),
                        )
                    )
                )
        current_label = None
        current_title = None
        current_lines = []

    def push_heading(level: int, name: str, awaiting_name: bool) -> None:
        while stack and stack[-1].level >= level:
            stack.pop()
        stack.append(_Heading(level=level, name=name, awaiting_name=awaiting_name))

    for raw in text.splitlines():
        stripped = raw.strip()

        # A heading such as "CHAPTER III" may have its name on the next line.
        if stack and stack[-1].awaiting_name and stripped:
            top = stack[-1]
            top.awaiting_name = False
            plain = _clean_inline(stripped)
            if plain.isupper() and len(plain) < _MAX_HEADING_LINE and not _PROVISION_RE.match(raw):
                top.name = f"{top.name}: {_title_case(plain)}"
                continue

        if not stripped:
            if current_label is not None:
                current_lines.append("")
            continue

        # Organising subheading such as "**Section 1. General Provisions**".
        bm = _BOLD_SUBSECTION_RE.match(raw)
        if bm:
            finish()
            name = _compose_name(f"Section {bm.group('num')}", bm.group("title"))
            push_heading(_SUBHEADING_LEVEL, name, awaiting_name=False)
            continue

        # Provision marker: "Section N." / "Article N." (arabic numerals).
        pm = _PROVISION_RE.match(raw)
        if pm:
            finish()
            word = "Section" if pm.group("kind").lower().startswith("sec") else "Article"
            current_label = f"{word} {pm.group('num')}"
            current_title, body_start = _extract_title(raw[pm.end():])
            body_start = re.sub(r"^[\s.:*\-\u2013\u2014]+", "", body_start)
            current_hierarchy = [h.name for h in stack]
            current_lines = [body_start]
            continue

        # Roman-numeral article heading (Constitution): a level-1 heading.
        rm = _ROMAN_ARTICLE_RE.match(raw)
        if rm and len(stripped) < _MAX_HEADING_LINE:
            finish()
            label = f"Article {rm.group('num')}"
            rest = rm.group("rest")
            push_heading(_LEVEL["article"], _compose_name(label, rest), awaiting_name=not _clean_inline(rest).strip(" .:-"))
            continue

        hm = _HEADING_RE.match(raw)
        # A bare "Chapter" with no numeral is ordinary prose unless it is "PRELIMINARY TITLE".
        is_heading = hm is not None and len(stripped) < _MAX_HEADING_LINE and (
            hm.group("num") or hm.group("kind") == "PRELIMINARY TITLE" or hm.group("kind").isupper()
        )
        if is_heading:
            finish()
            kind_key = hm.group("kind").lower()
            level = _LEVEL[kind_key]
            if kind_key == "preliminary title":
                label = "Preliminary Title"
            else:
                label = f"{hm.group('kind').title()} {hm.group('num') or ''}".strip()
            rest = hm.group("rest")
            name = _compose_name(label, rest)
            push_heading(level, name, awaiting_name=not _clean_inline(rest).strip(" .:-"))
            continue

        # A standalone all-caps line inside a heading (e.g. "STATE POLICIES") is a subheading.
        plain = _clean_inline(stripped)
        if (
            stack
            and plain.isupper()
            and len(plain) <= 80
            and not plain.endswith((".", ",", ";", ":"))
            and not plain.startswith(("(", "["))
        ):
            finish()
            push_heading(_SUBHEADING_LEVEL, _title_case(plain), awaiting_name=False)
            continue

        if _PREAMBLE_RE.match(raw) and len(stripped) < 40:
            finish()
            current_label = "Preamble"
            current_title = None
            current_hierarchy = []
            current_lines = []
            continue

        if _SIGNATURE_RE.match(raw):
            finish()
            break

        if current_label is not None:
            current_lines.append(raw)

    finish()

    # Some laws put the sign-off on the same line as the final section's text.
    if provisions and provisions[-1].label.startswith(("Section", "Article")):
        last = provisions[-1]
        m = _SIGNATURE_INLINE_RE.search(last.content)
        if m and m.start() > 0:
            last.content = last.content[: m.start()].rstrip()
    return provisions


def provision_key(label: str) -> tuple[str, str] | None:
    """Normalize "Section 11" / "Article 248 (part 2 of 3)" to ("section", "11") for matching summaries."""
    m = re.match(r"^\s*(Section|Sec\.|Article|Art\.)\s+(\d+[A-Za-z]?)", label, re.IGNORECASE)
    if not m:
        return None
    word = "section" if m.group(1).lower().startswith("sec") else "article"
    return word, m.group(2).upper()
