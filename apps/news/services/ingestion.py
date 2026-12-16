from django.db import transaction
from django.utils import timezone

from apps.news.models import NewsArticle

from .exceptions import NewsExtractionError
from .news_extractor import extract_news_from_url


def ingest_news_url(*, url: str, client=None) -> NewsArticle:
    article, _created = NewsArticle.objects.get_or_create(
        source_url=url.strip(),
        defaults={"status": NewsArticle.Status.PROCESSING},
    )
    article.status = NewsArticle.Status.PROCESSING
    article.error_message = ""
    article.save(update_fields=["status", "error_message", "updated_at"])

    try:
        result = extract_news_from_url(article.source_url, client=client)
    except NewsExtractionError as exc:
        article.status = NewsArticle.Status.FAILED
        article.error_message = str(exc)
        article.extracted_text = ""
        article.normalized_text = ""
        article.extracted_at = timezone.now()
        article.save(
            update_fields=[
                "status",
                "error_message",
                "extracted_text",
                "normalized_text",
                "extracted_at",
                "updated_at",
            ]
        )
        return article
    except Exception as exc:  # pragma: no cover - defensive
        article.status = NewsArticle.Status.FAILED
        article.error_message = f"Error inesperado durante la extracción: {exc}"
        article.extracted_at = timezone.now()
        article.save(update_fields=["status", "error_message", "extracted_at", "updated_at"])
        return article

    article.source_url = result.source_url
    article.title = result.title
    article.source_name = result.source_name
    article.published_at = result.published_at
    article.extracted_at = timezone.now()
    article.extracted_text = result.extracted_text
    article.normalized_text = result.normalized_text
    article.status = NewsArticle.Status.COMPLETED
    article.error_message = ""
    article.save(
        update_fields=[
            "source_url",
            "title",
            "source_name",
            "published_at",
            "extracted_at",
            "extracted_text",
            "normalized_text",
            "status",
            "error_message",
            "updated_at",
        ]
    )
    return article
