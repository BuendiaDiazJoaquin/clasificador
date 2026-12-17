from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import NewsURLForm
from .models import NewsArticle
from .services.ingestion import ingest_news_url


def news_list(request):
    articles = NewsArticle.objects.all()
    context = {"articles": articles, "form": NewsURLForm()}
    if request.headers.get("HX-Request"):
        return render(request, "news/partials/article_table.html", context)
    return render(request, "news/list.html", context)


@require_http_methods(["GET", "POST"])
def news_submit(request):
    if request.method == "POST":
        form = NewsURLForm(request.POST)
        if form.is_valid():
            article = ingest_news_url(url=form.cleaned_data["url"])
            if article.status == NewsArticle.Status.COMPLETED:
                messages.success(request, f"Noticia procesada: {article.title or article.source_url}")
            else:
                messages.error(request, f"No se pudo procesar la noticia: {article.error_message}")
            if request.headers.get("HX-Request"):
                context = {"articles": NewsArticle.objects.all(), "form": NewsURLForm()}
                return render(request, "news/partials/submit_result.html", context)
            return redirect("news:detail", pk=article.pk)
    else:
        form = NewsURLForm()
    return render(request, "news/submit.html", {"form": form})


def news_detail(request, pk: int):
    article = get_object_or_404(NewsArticle, pk=pk)
    latest_proposal = article.classification_proposals.order_by("-created_at").first()
    return render(request, "news/detail.html", {"article": article, "latest_proposal": latest_proposal})
