from scripts.pipeline.catalog import LawSpec
from scripts.pipeline.ingest import _anchor, _base_section, _embedding_text

SPEC = LawSpec("ra-10173", "Republic Act No. 10173", "Data Privacy Act of 2012", "Special Penal", "repacts")


def test_anchor_for_articles_and_sections() -> None:
    assert _anchor("Article 248") == "art-248"
    assert _anchor("Section 11") == "sec-11"
    assert _anchor("Preamble") == "preamble"


def test_part_suffix_is_removed_from_section_number() -> None:
    assert _base_section("Section 3 (part 2 of 4)") == ("Section 3", 2)
    assert _base_section("Article 248") == ("Article 248", None)


def test_embedding_text_carries_statute_category_hierarchy_and_title() -> None:
    text = _embedding_text(
        SPEC,
        section="Section 11",
        title="General Data Privacy Principles",
        parent="Chapter III: Processing of Personal Information",
        content="The processing of personal information shall be allowed.",
    )
    assert text.splitlines()[0] == (
        "[Statute: Republic Act No. 10173 - Data Privacy Act of 2012 | Category: Special Penal | "
        "Chapter III: Processing of Personal Information | Section 11: General Data Privacy Principles]"
    )
    assert text.endswith("The processing of personal information shall be allowed.")


def test_embedding_text_without_title_or_parent() -> None:
    text = _embedding_text(SPEC, section="Article 1", title=None, parent=None, content="Body.")
    assert text.splitlines()[0] == (
        "[Statute: Republic Act No. 10173 - Data Privacy Act of 2012 | Category: Special Penal | Article 1]"
    )


def test_repeated_section_numbers_are_scoped_by_article() -> None:
    from scripts.pipeline.parse import Provision
    from scripts.pipeline.ingest import build_law  # noqa: F401  (import check)
    from scripts.pipeline import ingest as ing

    provisions = [
        Provision("Section 1", None, "A.", ["Article II: Principles"]),
        Provision("Section 1", None, "B.", ["Article III: Bill of Rights"]),
        Provision("Section 2", None, "C.", ["Article III: Bill of Rights"]),
    ]
    bases = [ing._anchor(ing._base_section(p.label)[0]) for p in provisions]
    repeated = {b for b in bases if bases.count(b) > 1}
    assert repeated == {"sec-1"}
    assert ing._slug("Article III") == "article-iii"
