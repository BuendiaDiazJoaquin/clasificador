from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.documents.models import Document
from apps.news.models import NewsArticle

from .forms import DocumentCorrectionForm, NewsCorrectionForm, RejectProposalForm
from .models import ClassificationProposal
from .services.assisted_labeling_service import generate_document_proposal, generate_news_proposal
from .services.review_service import (
    ReviewActionError,
    approve_proposal,
    correct_document_proposal,
    correct_news_proposal,
    reject_proposal,
)

REVIEW_PERMISSION = "reviews.review_proposal"


def reviewer_required(view_func):
    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if user.is_superuser or user.is_staff or user.has_perm(REVIEW_PERMISSION):
            return view_func(request, *args, **kwargs)
        raise PermissionDenied

    return _wrapped


def _proposal_queryset():
    return ClassificationProposal.objects.select_related("document", "news_article", "reviewed_by")


@reviewer_required
def review_queue(request):
    proposals = _proposal_queryset()
    content_type = request.GET.get("type", "")
    status = request.GET.get("status", "")

    if content_type == "document":
        proposals = proposals.filter(document__isnull=False)
    elif content_type == "news":
        proposals = proposals.filter(news_article__isnull=False)

    valid_statuses = {choice for choice, _ in ClassificationProposal.Status.choices}
    if status in valid_statuses:
        proposals = proposals.filter(status=status)

    context = {
        "proposals": proposals,
        "content_type": content_type,
        "status": status,
        "status_choices": ClassificationProposal.Status.choices,
    }
    if request.headers.get("HX-Request"):
        return render(request, "reviews/partials/queue_table.html", context)
    return render(request, "reviews/queue.html", context)


@reviewer_required
def proposal_detail(request, pk: int):
    proposal = get_object_or_404(_proposal_queryset(), pk=pk)
    context = {
        "proposal": proposal,
        "reject_form": RejectProposalForm(),
    }
    if proposal.document_id:
        initial = {
            "document_type": (proposal.final_labels or proposal.proposed_labels or {}).get("document_type"),
            "topics": (proposal.final_labels or proposal.proposed_labels or {}).get("topics", []),
            "comment": proposal.review_comment,
        }
        context["correction_form"] = DocumentCorrectionForm(initial=initial)
        context["preview_text"] = proposal.document.normalized_text
    elif proposal.news_article_id:
        initial = {
            "sentiment": (proposal.final_labels or proposal.proposed_labels or {}).get("sentiment"),
            "impact": (proposal.final_labels or proposal.proposed_labels or {}).get("impact"),
            "comment": proposal.review_comment,
        }
        context["correction_form"] = NewsCorrectionForm(initial=initial)
        context["preview_text"] = proposal.news_article.normalized_text
    return render(request, "reviews/detail.html", context)


@reviewer_required
@require_POST
def generate_document_review(request, pk: int):
    document = get_object_or_404(Document, pk=pk)
    proposal = generate_document_proposal(document=document)
    if proposal.status == ClassificationProposal.Status.FAILED:
        messages.error(request, f"No se pudo generar la propuesta: {proposal.error_message}")
    else:
        messages.success(request, "Propuesta de clasificación generada.")
    return redirect("reviews:detail", pk=proposal.pk)


@reviewer_required
@require_POST
def generate_news_review(request, pk: int):
    article = get_object_or_404(NewsArticle, pk=pk)
    proposal = generate_news_proposal(article=article)
    if proposal.status == ClassificationProposal.Status.FAILED:
        messages.error(request, f"No se pudo generar la propuesta: {proposal.error_message}")
    else:
        messages.success(request, "Propuesta de clasificación generada.")
    return redirect("reviews:detail", pk=proposal.pk)


@reviewer_required
@require_POST
def approve(request, pk: int):
    try:
        approve_proposal(proposal_id=pk, user=request.user)
        messages.success(request, "Propuesta aprobada.")
    except (ReviewActionError, ClassificationProposal.DoesNotExist) as exc:
        messages.error(request, str(exc))
    return redirect("reviews:detail", pk=pk)


@reviewer_required
@require_POST
def reject(request, pk: int):
    form = RejectProposalForm(request.POST)
    comment = ""
    if form.is_valid():
        comment = form.cleaned_data["comment"]
    try:
        reject_proposal(proposal_id=pk, user=request.user, comment=comment)
        messages.success(request, "Propuesta rechazada.")
    except (ReviewActionError, ClassificationProposal.DoesNotExist) as exc:
        messages.error(request, str(exc))
    return redirect("reviews:detail", pk=pk)


@reviewer_required
@require_POST
def correct(request, pk: int):
    proposal = get_object_or_404(ClassificationProposal, pk=pk)
    try:
        if proposal.document_id:
            form = DocumentCorrectionForm(request.POST)
            if not form.is_valid():
                messages.error(request, "Corrige los errores del formulario.")
                return redirect("reviews:detail", pk=pk)
            correct_document_proposal(
                proposal_id=pk,
                user=request.user,
                document_type=form.cleaned_data["document_type"],
                topics=form.cleaned_data["topics"],
                comment=form.cleaned_data["comment"],
            )
        elif proposal.news_article_id:
            form = NewsCorrectionForm(request.POST)
            if not form.is_valid():
                messages.error(request, "Corrige los errores del formulario.")
                return redirect("reviews:detail", pk=pk)
            correct_news_proposal(
                proposal_id=pk,
                user=request.user,
                sentiment=form.cleaned_data["sentiment"],
                impact=form.cleaned_data["impact"],
                comment=form.cleaned_data["comment"],
            )
        else:
            messages.error(request, "La propuesta no tiene un objetivo válido.")
            return redirect("reviews:detail", pk=pk)
        messages.success(request, "Propuesta corregida y guardada.")
    except (ReviewActionError, ClassificationProposal.DoesNotExist) as exc:
        messages.error(request, str(exc))
    return redirect("reviews:detail", pk=pk)
