from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class ClassificationProposal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        APPROVED = "approved", "Aprobada"
        CORRECTED = "corrected", "Corregida"
        REJECTED = "rejected", "Rechazada"
        FAILED = "failed", "Fallida"

    class Provider(models.TextChoices):
        GEMINI = "gemini", "Gemini"

    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="classification_proposals",
    )
    news_article = models.ForeignKey(
        "news.NewsArticle",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="classification_proposals",
    )
    provider = models.CharField(max_length=50, choices=Provider.choices, default=Provider.GEMINI)
    model_name = models.CharField(max_length=120, blank=True)
    prompt_version = models.CharField(max_length=50, blank=True)
    input_char_count = models.PositiveIntegerField(default=0)
    proposed_labels = models.JSONField(default=dict, blank=True)
    justifications = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    error_message = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_classification_proposals",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_comment = models.TextField(blank=True)
    final_labels = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(document__isnull=False) & Q(news_article__isnull=True))
                    | (Q(document__isnull=True) & Q(news_article__isnull=False))
                ),
                name="reviews_proposal_exactly_one_target",
            )
        ]
        permissions = [
            ("review_proposal", "Can review assisted classification proposals"),
        ]

    def clean(self):
        super().clean()
        has_document = self.document_id is not None
        has_news = self.news_article_id is not None
        if has_document == has_news:
            raise ValidationError("La propuesta debe estar asociada a un documento o a una noticia, no a ambos.")

    @property
    def target(self):
        return self.document or self.news_article

    @property
    def target_type(self) -> str:
        if self.document_id:
            return "document"
        if self.news_article_id:
            return "news"
        return ""

    @property
    def target_label(self) -> str:
        if self.document_id:
            return self.document.original_name
        if self.news_article_id:
            return self.news_article.title or self.news_article.source_url
        return ""

    def __str__(self) -> str:
        return f"Proposal #{self.pk} ({self.target_type}) - {self.status}"
