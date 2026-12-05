from scripts.pipeline.parse import MAX_PROVISION_CHARS, parse_law_text, provision_key
from scripts.pipeline.summaries import attach_summaries, parse_enacted_date, parse_section_summaries


def test_republic_act_sections_with_italic_titles_and_chapters() -> None:
    text = """
Fifteenth Congress Second Regular Session

**REPUBLIC ACT NO. 10173**

**CHAPTER III PROCESSING OF PERSONAL INFORMATION**

**Section 11.** *General Data Privacy Principles.* The processing of personal information shall be allowed.

**Section 12.** *Criteria for Lawful Processing.* Processing is allowed only when one of the conditions applies.
"""
    provisions = parse_law_text(text)
    assert [p.label for p in provisions] == ["Section 11", "Section 12"]
    assert provisions[0].title == "General Data Privacy Principles"
    assert provisions[0].content.startswith("The processing of personal information")
    assert provisions[0].hierarchy_path == "Chapter III: Processing of Personal Information > Section 11"


def test_inline_bold_marker_is_split_onto_its_own_provision() -> None:
    text = (
        "**Section 3.** *Definitions.* Terms are defined here. **Section 4.** *Scope.* This Act applies broadly."
    )
    labels = [p.label for p in parse_law_text(text)]
    assert labels == ["Section 3", "Section 4"]


def test_bold_title_inside_marker_is_still_a_provision() -> None:
    text = "Some preceding text ends here. **Article 10. *Injurious Products.*** – Whenever the departments find a product unsafe."
    provisions = parse_law_text(text)
    assert [p.label for p in provisions] == ["Article 10"]
    assert provisions[0].content.startswith("Whenever the departments")


def test_uppercase_civil_code_article_after_a_subheading() -> None:
    text = (
        "**SECTION 3 Alternative Obligations**\n\n"
        "ARTICLE 1199. A person alternatively bound shall perform one of them.\n\n"
        "ARTICLE 1200. The debtor shall choose."
    )
    provisions = parse_law_text(text)
    assert [p.label for p in provisions] == ["Article 1199", "Article 1200"]
    assert provisions[0].hierarchy == ["Section 3: Alternative Obligations"]


def test_bold_only_section_heading_is_a_subheading_not_a_provision() -> None:
    text = (
        "**Chapter 3. System of Absolute Community**\n\n"
        "**Section 1. General Provisions**\n\n"
        "**Article 88.** The absolute community of property shall commence at marriage."
    )
    provisions = parse_law_text(text)
    assert [p.label for p in provisions] == ["Article 88"]
    assert provisions[0].hierarchy == [
        "Chapter 3: System of Absolute Community",
        "Section 1: General Provisions",
    ]


def test_roman_constitution_articles_with_name_on_next_line() -> None:
    text = (
        "ARTICLE III\n"
        "BILL OF RIGHTS\n\n"
        "Section 1. No person shall be deprived of life, liberty, or property without due process of law.\n\n"
        "Section 2. The right of the people to be secure shall not be violated."
    )
    provisions = parse_law_text(text)
    assert [p.label for p in provisions] == ["Section 1", "Section 2"]
    assert provisions[0].hierarchy == ["Article III: Bill of Rights"]


def test_standalone_uppercase_line_inside_article_becomes_subheading() -> None:
    text = (
        "ARTICLE II\n"
        "DECLARATION OF PRINCIPLES\n\n"
        "Section 1. The Philippines is a democratic State.\n\n"
        "STATE POLICIES\n\n"
        "Section 6. The separation of Church and State shall be inviolable."
    )
    sections = {p.label: p for p in parse_law_text(text)}
    assert sections["Section 6"].hierarchy[-1] == "State Policies"


def test_signature_block_is_not_part_of_the_last_provision() -> None:
    text = (
        "**Section 9.** *Effectivity.* This Act shall take effect after publication.\n\n"
        "Approved: AUG 15 2012\n\n(Sgd.) BENIGNO S. AQUINO III\n"
    )
    provisions = parse_law_text(text)
    assert provisions[-1].content == "This Act shall take effect after publication."


def test_long_provision_is_split_into_numbered_parts() -> None:
    paragraph = "The offender shall be liable under this section for each act committed. " * 30
    text = f"**Section 5.** *Long.* {paragraph}\n\n{paragraph}\n\n{paragraph}"
    parts = [p for p in parse_law_text(text) if p.label.startswith("Section 5")]
    assert len(parts) > 1
    assert all("(part" in p.label for p in parts)
    assert all(len(p.content) <= MAX_PROVISION_CHARS for p in parts)


def test_provision_key_normalises_labels() -> None:
    assert provision_key("Section 11") == ("section", "11")
    assert provision_key("Article 248 (part 2 of 3)") == ("article", "248")
    assert provision_key("Preamble") is None


def test_section_summaries_are_matched_to_provisions() -> None:
    sections_json = (
        '[{"title": "Section 1. Short Title", "summary": "Names the Act."},'
        ' {"title": "Section 11. General Data Privacy Principles", "summary": "Lists the core rules."}]'
    )
    lookup = parse_section_summaries(sections_json)
    assert lookup[("section", "11")] == "Lists the core rules."

    text = (
        "**Section 1.** *Short Title.* This Act is the Data Privacy Act.\n\n"
        "**Section 11.** *General Data Privacy Principles.* Processing must be fair."
    )
    provisions = parse_law_text(text)
    attached = attach_summaries(provisions, sections_json)
    assert attached == {0: "Names the Act.", 1: "Lists the core rules."}


def test_malformed_summary_json_is_ignored() -> None:
    assert parse_section_summaries("not json") == {}
    assert parse_section_summaries(None) == {}
    assert parse_section_summaries("[]") == {}


def test_enacted_date_parsing() -> None:
    assert parse_enacted_date("September 2, 1946").isoformat() == "1946-09-02"
    assert parse_enacted_date("garbage") is None
    assert parse_enacted_date(None) is None


def test_penal_code_style_title_before_dash() -> None:
    text = (
        "**Article 248.** _Murder._ -Any person who, not falling within the provisions of article 246, "
        "shall kill another.\n\n"
        "**Article 14.** _Aggravating circumstances._ -The following are aggravating circumstances."
    )
    provisions = parse_law_text(text)
    assert [p.title for p in provisions] == ["Murder", "Aggravating circumstances"]
    assert provisions[0].content.startswith("Any person who, not falling")
