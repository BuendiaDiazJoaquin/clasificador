from django.db import transaction
from django.utils import timezone

from ..models import ClassificationProposal
from .validation import ProposalValidationError, labels_from_document_form, labels_from_news_form


class ReviewActionError(Exception):
    pass


def _get_pending_proposal_for_update(pk: int) -> ClassificationProposal:
    proposal = (
        ClassificationProposal.objects.select_for_update(of=("self",))
        .select_related("document", "news_article", "reviewed_by")
        .get(pk=pk)
    )
    if proposal.status != ClassificationProposal.Status.PENDING:
        raise ReviewActionError("Solo se pueden revisar propuestas pendientes.")
    return proposal


@transaction.atomic
def approve_proposal(*, proposal_id: int, user) -> ClassificationProposal:
    proposal = _get_pending_proposal_for_update(proposal_id)
    if not proposal.proposed_labels:
        raise ReviewActionError("La propuesta no contiene etiquetas válidas para aprobar.")
    proposal.final_labels = proposal.proposed_labels
    proposal.status = ClassificationProposal.Status.APPROVED
    proposal.reviewed_by = user
    proposal.reviewed_at = timezone.now()
    proposal.review_comment = ""
    proposal.save(
        update_fields=["final_labels", "status", "reviewed_by", "reviewed_at", "review_comment", "updated_at"]
    )
    return proposal


@transaction.atomic
def reject_proposal(*, proposal_id: int, user, comment: str = "") -> ClassificationProposal:
    proposal = _get_pending_proposal_for_update(proposal_id)
    proposal.status = ClassificationProposal.Status.REJECTED
    proposal.reviewed_by = user
    proposal.reviewed_at = timezone.now()
    proposal.review_comment = (comment or "").strip()
    proposal.final_labels = None
    proposal.save(
        update_fields=["status", "reviewed_by", "reviewed_at", "review_comment", "final_labels", "updated_at"]
    )
    return proposal


@transaction.atomic
def correct_document_proposal(*, proposal_id: int, user, document_type: str, topics: list[str], comment: str = "") -> ClassificationProposal:
    proposal = _get_pending_proposal_for_update(proposal_id)
    if not proposal.document_id:
        raise ReviewActionError("La propuesta no corresponde a un documento.")
    try:
        final_labels = labels_from_document_form(document_type=document_type, topics=topics)
    except ProposalValidationError as exc:
        raise ReviewActionError(str(exc)) from exc

    proposal.final_labels = final_labels
    proposal.status = ClassificationProposal.Status.CORRECTED
    proposal.reviewed_by = user
    proposal.reviewed_at = timezone.now()
    proposal.review_comment = (comment or "").strip()
    proposal.save(
        update_fields=["final_labels", "status", "reviewed_by", "reviewed_at", "review_comment", "updated_at"]
    )
    return proposal


@transaction.atomic
def correct_news_proposal(*, proposal_id: int, user, sentiment: str, impact: str, comment: str = "") -> ClassificationProposal:
    proposal = _get_pending_proposal_for_update(proposal_id)
    if not proposal.news_article_id:
        raise ReviewActionError("La propuesta no corresponde a una noticia.")
    try:
        final_labels = labels_from_news_form(sentiment=sentiment, impact=impact)
    except ProposalValidationError as exc:
        raise ReviewActionError(str(exc)) from exc

    proposal.final_labels = final_labels
    proposal.status = ClassificationProposal.Status.CORRECTED
    proposal.reviewed_by = user
    proposal.reviewed_at = timezone.now()
    proposal.review_comment = (comment or "").strip()
    proposal.save(
        update_fields=["final_labels", "status", "reviewed_by", "reviewed_at", "review_comment", "updated_at"]
    )
    return proposal
