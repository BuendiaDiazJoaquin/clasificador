from django.contrib import admin

from .models import ClassificationProposal


@admin.register(ClassificationProposal)
class ClassificationProposalAdmin(admin.ModelAdmin):
    list_display = ("id", "target_type", "target_label", "status", "provider", "model_name", "reviewed_by", "created_at")
    list_filter = ("status", "provider", "created_at")
    search_fields = ("document__original_name", "news_article__title", "news_article__source_url", "error_message")
    readonly_fields = ("created_at", "updated_at", "reviewed_at")
