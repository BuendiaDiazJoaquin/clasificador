from unittest.mock import patch

import pytest

from apps.documents.models import Document
from apps.news.models import NewsArticle
from apps.reviews.models import ClassificationProposal
from apps.reviews.services.assisted_labeling_service import (
    generate_document_proposal,
    generate_news_proposal,
)
from apps.reviews.services.dataset_service import get_latest_approved_document_labels, get_latest_approved_news_labels
from apps.reviews.services.review_service import (
    ReviewActionError,
    approve_proposal,
    correct_document_proposal,
    correct_news_proposal,
    reject_proposal,
)
from ml.labeling.gemini_client import GeminiResponse


@pytest.fixture
def document(db):
    return Document.objects.create(
        original_name="tesis.pdf",
        file="documents/tesis.pdf",
        normalized_text="Contenido académico sobre medicina y tecnología.",
        status=Document.Status.COMPLETED,
    )


@pytest.fixture
def article(db):
    return NewsArticle.objects.create(
        source_url="https://example.com/news",
        title="Noticia",
        normalized_text="El gobierno informó sobre un terremoto con daños graves.",
        status=NewsArticle.Status.COMPLETED,
    )


@pytest.mark.django_db
def test_generate_document_proposal_persists_pending(document):
    fake = GeminiResponse(
        text="{}",
        data={
            "document_type": "TESIS",
            "topics": ["MEDICINA", "TECNOLOGIA"],
            "document_type_justification": "Es una tesis.",
            "topics_justification": "Trata medicina y tecnología.",
        },
        model_name="gemini-test",
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        proposal = generate_document_proposal(document=document)

    assert proposal.status == ClassificationProposal.Status.PENDING
    assert proposal.document_id == document.id
    assert proposal.proposed_labels["document_type"] == "TESIS"
    assert ClassificationProposal.objects.count() == 1


@pytest.mark.django_db
def test_generate_news_proposal_persists_pending(article):
    fake = GeminiResponse(
        text="{}",
        data={
            "sentiment": "NEUTRAL",
            "impact": "NEGATIVO",
            "sentiment_justification": "Lenguaje objetivo.",
            "impact_justification": "Describe daños.",
        },
        model_name="gemini-test",
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        proposal = generate_news_proposal(article=article)

    assert proposal.status == ClassificationProposal.Status.PENDING
    assert proposal.proposed_labels["impact"] == "NEGATIVO"


@pytest.mark.django_db
def test_new_proposal_does_not_overwrite_previous(document):
    fake = GeminiResponse(
        text="{}",
        data={
            "document_type": "TESIS",
            "topics": ["MEDICINA"],
            "document_type_justification": "A",
            "topics_justification": "B",
        },
        model_name="gemini-test",
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        p1 = generate_document_proposal(document=document)
        p2 = generate_document_proposal(document=document)
    assert p1.id != p2.id
    assert ClassificationProposal.objects.filter(document=document).count() == 2


@pytest.mark.django_db
def test_invalid_response_creates_failed_proposal(document):
    fake = GeminiResponse(text="{}", data={"bad": "payload"}, model_name="gemini-test")
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        proposal = generate_document_proposal(document=document)
    assert proposal.status == ClassificationProposal.Status.FAILED
    assert proposal.error_message


@pytest.mark.django_db
def test_approve_correction_rejection_and_dataset(document, django_user_model):
    reviewer = django_user_model.objects.create_user(username="rev", password="x")
    fake = GeminiResponse(
        text="{}",
        data={
            "document_type": "TESIS",
            "topics": ["MEDICINA"],
            "document_type_justification": "A",
            "topics_justification": "B",
        },
        model_name="gemini-test",
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        p1 = generate_document_proposal(document=document)
        p2 = generate_document_proposal(document=document)
        p3 = generate_document_proposal(document=document)

    approved = approve_proposal(proposal_id=p1.id, user=reviewer)
    corrected = correct_document_proposal(
        proposal_id=p2.id, user=reviewer, document_type="INVESTIGACION", topics=["TECNOLOGIA"]
    )
    rejected = reject_proposal(proposal_id=p3.id, user=reviewer, comment="No aplica")

    assert approved.status == ClassificationProposal.Status.APPROVED
    assert approved.final_labels == approved.proposed_labels
    assert corrected.status == ClassificationProposal.Status.CORRECTED
    assert corrected.final_labels["document_type"] == "INVESTIGACION"
    assert rejected.status == ClassificationProposal.Status.REJECTED
    assert rejected.final_labels is None

    dataset = get_latest_approved_document_labels()
    assert len(dataset) == 1
    assert dataset[0].id == p2.id


@pytest.mark.django_db
def test_cannot_review_twice(document, django_user_model):
    reviewer = django_user_model.objects.create_user(username="rev2", password="x")
    proposal = ClassificationProposal.objects.create(
        document=document,
        proposed_labels={"document_type": "TESIS", "topics": ["MEDICINA"]},
        justifications={"document_type": "a", "topics": "b"},
        status=ClassificationProposal.Status.PENDING,
    )
    approve_proposal(proposal_id=proposal.id, user=reviewer)
    with pytest.raises(ReviewActionError):
        reject_proposal(proposal_id=proposal.id, user=reviewer)


@pytest.mark.django_db
def test_news_correction_and_dataset(article, django_user_model):
    reviewer = django_user_model.objects.create_user(username="rev3", password="x")
    proposal = ClassificationProposal.objects.create(
        news_article=article,
        proposed_labels={"sentiment": "NEUTRAL", "impact": "NEGATIVO"},
        justifications={"sentiment": "a", "impact": "b"},
        status=ClassificationProposal.Status.PENDING,
    )
    corrected = correct_news_proposal(proposal_id=proposal.id, user=reviewer, sentiment="NEGATIVO", impact="NEGATIVO")
    assert corrected.final_labels["sentiment"] == "NEGATIVO"
    dataset = get_latest_approved_news_labels()
    assert len(dataset) == 1
    assert dataset[0].news_article_id == article.id


@pytest.mark.django_db
def test_empty_content_fails(document):
    document.normalized_text = ""
    document.save(update_fields=["normalized_text"])
    proposal = generate_document_proposal(document=document)
    assert proposal.status == ClassificationProposal.Status.FAILED
    assert "vacío" in proposal.error_message.lower()


@pytest.mark.django_db
def test_oversized_content_fails(document, settings):
    settings.GEMINI_MAX_INPUT_CHARS = 10
    proposal = generate_document_proposal(document=document)
    assert proposal.status == ClassificationProposal.Status.FAILED
    assert "excede" in proposal.error_message.lower()


@pytest.mark.django_db
def test_gemini_api_error_is_reported_with_details(document):
    from google.genai import errors

    err = errors.ClientError(
        400,
        {"error": {"message": "API key not valid", "status": "INVALID_ARGUMENT"}},
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels") as mock:
        from apps.reviews.services.assisted_labeling_service import GeminiClientError

        mock.side_effect = GeminiClientError(
            "No se pudo obtener una respuesta de Gemini (400 INVALID_ARGUMENT): API key not valid"
        )
        proposal = generate_document_proposal(document=document)
    assert proposal.status == ClassificationProposal.Status.FAILED
    assert "INVALID_ARGUMENT" in proposal.error_message
    assert "API key not valid" in proposal.error_message
