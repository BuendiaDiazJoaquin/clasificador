from unittest.mock import patch

import pytest
from django.urls import reverse

from apps.documents.models import Document
from apps.news.models import NewsArticle
from apps.reviews.models import ClassificationProposal
from ml.labeling.gemini_client import GeminiResponse


@pytest.fixture
def reviewer(db, django_user_model):
    from django.contrib.auth.models import Permission

    user = django_user_model.objects.create_user(username="reviewer", password="pass12345")
    perm = Permission.objects.get(codename="review_proposal")
    user.user_permissions.add(perm)
    return user


@pytest.fixture
def document(db):
    return Document.objects.create(
        original_name="doc.pdf",
        file="documents/doc.pdf",
        normalized_text="Texto de prueba sobre ingeniería.",
        status=Document.Status.COMPLETED,
    )


@pytest.fixture
def article(db):
    return NewsArticle.objects.create(
        source_url="https://example.com/n1",
        title="N1",
        normalized_text="Noticia de prueba.",
        status=NewsArticle.Status.COMPLETED,
    )


@pytest.mark.django_db
def test_queue_requires_auth(client):
    response = client.get(reverse("reviews:queue"))
    assert response.status_code == 302
    assert "login" in response.url


@pytest.mark.django_db
def test_queue_requires_permission(client, django_user_model):
    user = django_user_model.objects.create_user(username="basic", password="pass12345")
    client.force_login(user)
    response = client.get(reverse("reviews:queue"))
    assert response.status_code == 403


@pytest.mark.django_db
def test_generate_document_proposal_view(client, reviewer, document):
    client.force_login(reviewer)
    fake = GeminiResponse(
        text="{}",
        data={
            "document_type": "INFORME_TECNICO",
            "topics": ["INGENIERIA"],
            "document_type_justification": "Informe.",
            "topics_justification": "Ingeniería.",
        },
        model_name="gemini-test",
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        response = client.post(reverse("reviews:generate_document", args=[document.pk]))
    assert response.status_code == 302
    proposal = ClassificationProposal.objects.get(document=document)
    assert response.url == reverse("reviews:detail", args=[proposal.pk])


@pytest.mark.django_db
def test_generate_news_proposal_view(client, reviewer, article):
    client.force_login(reviewer)
    fake = GeminiResponse(
        text="{}",
        data={
            "sentiment": "NEUTRAL",
            "impact": "INDETERMINADO",
            "sentiment_justification": "Objetiva.",
            "impact_justification": "No hay datos suficientes.",
        },
        model_name="gemini-test",
    )
    with patch("apps.reviews.services.assisted_labeling_service.generate_structured_labels", return_value=fake):
        response = client.post(reverse("reviews:generate_news", args=[article.pk]))
    assert response.status_code == 302
    assert ClassificationProposal.objects.filter(news_article=article).exists()


@pytest.mark.django_db
def test_approve_view(client, reviewer, document):
    proposal = ClassificationProposal.objects.create(
        document=document,
        proposed_labels={"document_type": "LIBRO", "topics": ["EDUCACION"]},
        justifications={"document_type": "a", "topics": "b"},
        status=ClassificationProposal.Status.PENDING,
    )
    client.force_login(reviewer)
    response = client.post(reverse("reviews:approve", args=[proposal.pk]))
    assert response.status_code == 302
    proposal.refresh_from_db()
    assert proposal.status == ClassificationProposal.Status.APPROVED
    assert proposal.reviewed_by_id == reviewer.id


@pytest.mark.django_db
def test_reject_view(client, reviewer, article):
    proposal = ClassificationProposal.objects.create(
        news_article=article,
        proposed_labels={"sentiment": "NEUTRAL", "impact": "NEUTRAL"},
        justifications={"sentiment": "a", "impact": "b"},
        status=ClassificationProposal.Status.PENDING,
    )
    client.force_login(reviewer)
    response = client.post(reverse("reviews:reject", args=[proposal.pk]), {"comment": "No coincide"})
    assert response.status_code == 302
    proposal.refresh_from_db()
    assert proposal.status == ClassificationProposal.Status.REJECTED
    assert proposal.review_comment == "No coincide"


@pytest.mark.django_db
def test_correct_view(client, reviewer, document):
    proposal = ClassificationProposal.objects.create(
        document=document,
        proposed_labels={"document_type": "LIBRO", "topics": ["EDUCACION"]},
        justifications={"document_type": "a", "topics": "b"},
        status=ClassificationProposal.Status.PENDING,
    )
    client.force_login(reviewer)
    response = client.post(
        reverse("reviews:correct", args=[proposal.pk]),
        {"document_type": "TESIS", "topics": ["MEDICINA", "TECNOLOGIA"], "comment": "Ajuste"},
    )
    assert response.status_code == 302
    proposal.refresh_from_db()
    assert proposal.status == ClassificationProposal.Status.CORRECTED
    assert proposal.final_labels["document_type"] == "TESIS"


@pytest.mark.django_db
def test_staff_can_access_without_explicit_perm(client, django_user_model):
    staff = django_user_model.objects.create_user(username="staff", password="pass12345", is_staff=True)
    client.force_login(staff)
    response = client.get(reverse("reviews:queue"))
    assert response.status_code == 200
