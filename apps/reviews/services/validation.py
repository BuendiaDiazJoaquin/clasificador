from typing import Any

from pydantic import ValidationError

from ml.labeling.schemas import DocumentLabelsSchema, NewsLabelsSchema


class ProposalValidationError(ValueError):
    pass


def validate_document_labels(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = DocumentLabelsSchema.model_validate(payload)
    except ValidationError as exc:
        raise ProposalValidationError("; ".join(err["msg"] for err in exc.errors())) from exc
    return {
        "proposed_labels": {
            "document_type": parsed.document_type,
            "topics": parsed.topics,
        },
        "justifications": {
            "document_type": parsed.document_type_justification,
            "topics": parsed.topics_justification,
        },
    }


def validate_news_labels(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        parsed = NewsLabelsSchema.model_validate(payload)
    except ValidationError as exc:
        raise ProposalValidationError("; ".join(err["msg"] for err in exc.errors())) from exc
    return {
        "proposed_labels": {
            "sentiment": parsed.sentiment,
            "impact": parsed.impact,
        },
        "justifications": {
            "sentiment": parsed.sentiment_justification,
            "impact": parsed.impact_justification,
        },
    }


def labels_from_document_form(*, document_type: str, topics: list[str]) -> dict[str, Any]:
    return validate_document_labels(
        {
            "document_type": document_type,
            "topics": topics,
            "document_type_justification": "Corregido por revisor humano.",
            "topics_justification": "Corregido por revisor humano.",
        }
    )["proposed_labels"]


def labels_from_news_form(*, sentiment: str, impact: str) -> dict[str, Any]:
    return validate_news_labels(
        {
            "sentiment": sentiment,
            "impact": impact,
            "sentiment_justification": "Corregido por revisor humano.",
            "impact_justification": "Corregido por revisor humano.",
        }
    )["proposed_labels"]
