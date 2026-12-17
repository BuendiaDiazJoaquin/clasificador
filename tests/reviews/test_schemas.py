import pytest

from apps.reviews.services.validation import (
    ProposalValidationError,
    validate_document_labels,
    validate_news_labels,
)


def test_validate_document_labels_ok():
    result = validate_document_labels(
        {
            "document_type": "TESIS",
            "topics": ["MEDICINA", "TECNOLOGIA"],
            "document_type_justification": "Es una tesis.",
            "topics_justification": "Trata medicina y tecnología.",
        }
    )
    assert result["proposed_labels"]["document_type"] == "TESIS"
    assert result["proposed_labels"]["topics"] == ["MEDICINA", "TECNOLOGIA"]


def test_validate_document_labels_rejects_invalid_category():
    with pytest.raises(ProposalValidationError):
        validate_document_labels(
            {
                "document_type": "PAPER",
                "topics": ["MEDICINA"],
                "document_type_justification": "x",
                "topics_justification": "y",
            }
        )


def test_validate_document_labels_rejects_duplicates():
    with pytest.raises(ProposalValidationError):
        validate_document_labels(
            {
                "document_type": "TESIS",
                "topics": ["MEDICINA", "MEDICINA"],
                "document_type_justification": "x",
                "topics_justification": "y",
            }
        )


def test_validate_news_labels_ok():
    result = validate_news_labels(
        {
            "sentiment": "NEUTRAL",
            "impact": "NEGATIVO",
            "sentiment_justification": "Lenguaje objetivo.",
            "impact_justification": "Describe daños.",
        }
    )
    assert result["proposed_labels"]["sentiment"] == "NEUTRAL"
    assert result["proposed_labels"]["impact"] == "NEGATIVO"


def test_validate_news_labels_rejects_invalid_impact():
    with pytest.raises(ProposalValidationError):
        validate_news_labels(
            {
                "sentiment": "NEUTRAL",
                "impact": "CRITICO",
                "sentiment_justification": "x",
                "impact_justification": "y",
            }
        )
