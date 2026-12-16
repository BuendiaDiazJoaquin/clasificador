from django.shortcuts import render

from apps.documents.models import Document
from apps.news.models import NewsArticle


def home(request):
    context = {
        "document_count": Document.objects.count(),
        "news_count": NewsArticle.objects.count(),
        "recent_documents": Document.objects.all()[:5],
        "recent_news": NewsArticle.objects.all()[:5],
    }
    return render(request, "dashboard/home.html", context)
