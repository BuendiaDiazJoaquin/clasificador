from django.contrib import admin

from .models import NewsArticle


@admin.register(NewsArticle)
class NewsArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "source_name", "status", "published_at", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("title", "source_url", "source_name", "error_message")
