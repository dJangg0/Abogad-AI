from scripts.gen_flashcards import Card, FlashcardBatch, validate_card


def _card(basis: str) -> Card:
    return Card(question="What is the penalty for murder?", answer="Reclusion perpetua.", legal_basis=basis,
                difficulty="basic")


def test_card_with_matching_basis_is_accepted() -> None:
    assert validate_card(_card("Act No. 3815 (Revised Penal Code), Article 248"), "Act No. 3815", "Article 248") is None


def test_card_naming_a_different_section_is_rejected() -> None:
    reason = validate_card(_card("Act No. 3815, Article 249"), "Act No. 3815", "Article 248")
    assert reason and "Article 248" in reason


def test_card_naming_a_different_law_is_rejected() -> None:
    reason = validate_card(_card("Republic Act No. 9262, Section 3"), "Act No. 3815", "Section 3")
    assert reason and "Act No. 3815" in reason


def test_batch_schema_rejects_unknown_difficulty() -> None:
    import pydantic
    import pytest

    with pytest.raises(pydantic.ValidationError):
        FlashcardBatch.model_validate({"cards": [{"question": "Long enough question?", "answer": "Answer.",
                                                  "legal_basis": "X, Y", "difficulty": "expert"}]})
