from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("original_name", "status", "mime_type", "file_size", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("original_name", "error_message")
