from django.conf import settings
from django.db import transaction

from apps.documents.models import Document
from apps.news.models import NewsArticle
from ml.labeling.gemini_client import GeminiClientError, generate_structured_labels
from ml.labeling.prompts import document_labeling, news_labeling
from ml.labeling.schemas import (
    DOCUMENT_PROMPT_VERSION,
    NEWS_PROMPT_VERSION,
    document_response_json_schema,
    news_response_json_schema,
)

from ..models import ClassificationProposal
from .validation import ProposalValidationError, validate_document_labels, validate_news_labels


class AssistedLabelingError(Exception):
    pass


def _get_content_or_error(text: str) -> str:
    content = (text or "").strip()
    if not content:
        raise AssistedLabelingError("El contenido normalizado está vacío. No se puede clasificar.")
    max_chars = int(settings.GEMINI_MAX_INPUT_CHARS)
    if len(content) > max_chars:
        raise AssistedLabelingError(
            f"El contenido excede el límite de {max_chars} caracteres para clasificación asistida. "
            "No se envió a Gemini para evitar una clasificación incompleta."
        )
    return content


def _create_failed_proposal(*, document=None, news_article=None, model_name="", prompt_version="", input_char_count=0, error_message=""):
    return ClassificationProposal.objects.create(
        document=document,
        news_article=news_article,
        provider=ClassificationProposal.Provider.GEMINI,
        model_name=model_name,
        prompt_version=prompt_version,
        input_char_count=input_char_count,
        proposed_labels={},
        justifications={},
        status=ClassificationProposal.Status.FAILED,
        error_message=error_message[:1000],
    )


def generate_document_proposal(*, document: Document) -> ClassificationProposal:
    content = ""
    try:
        content = _get_content_or_error(document.normalized_text)
        prompt = document_labeling.build_prompt(content=content)
        response = generate_structured_labels(
            prompt=prompt,
            response_json_schema=document_response_json_schema(),
        )
        validated = validate_document_labels(response.data)
        return ClassificationProposal.objects.create(
            document=document,
            provider=ClassificationProposal.Provider.GEMINI,
            model_name=response.model_name,
            prompt_version=DOCUMENT_PROMPT_VERSION,
            input_char_count=len(content),
            proposed_labels=validated["proposed_labels"],
            justifications=validated["justifications"],
            status=ClassificationProposal.Status.PENDING,
        )
    except (AssistedLabelingError, GeminiClientError, ProposalValidationError) as exc:
        return _create_failed_proposal(
            document=document,
            model_name=getattr(settings, "GEMINI_MODEL", "") or "",
            prompt_version=DOCUMENT_PROMPT_VERSION,
            input_char_count=len(content),
            error_message=str(exc),
        )


def generate_news_proposal(*, article: NewsArticle) -> ClassificationProposal:
    content = ""
    try:
        content = _get_content_or_error(article.normalized_text)
        prompt = news_labeling.build_prompt(content=content)
        response = generate_structured_labels(
            prompt=prompt,
            response_json_schema=news_response_json_schema(),
        )
        validated = validate_news_labels(response.data)
        return ClassificationProposal.objects.create(
            news_article=article,
            provider=ClassificationProposal.Provider.GEMINI,
            model_name=response.model_name,
            prompt_version=NEWS_PROMPT_VERSION,
            input_char_count=len(content),
            proposed_labels=validated["proposed_labels"],
            justifications=validated["justifications"],
            status=ClassificationProposal.Status.PENDING,
        )
    except (AssistedLabelingError, GeminiClientError, ProposalValidationError) as exc:
        return _create_failed_proposal(
            news_article=article,
            model_name=getattr(settings, "GEMINI_MODEL", "") or "",
            prompt_version=NEWS_PROMPT_VERSION,
            input_char_count=len(content),
            error_message=str(exc),
        )
