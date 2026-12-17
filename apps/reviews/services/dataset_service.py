from apps.reviews.models import ClassificationProposal


def get_approved_document_labels():
    return (
        ClassificationProposal.objects.filter(
            status__in=[ClassificationProposal.Status.APPROVED, ClassificationProposal.Status.CORRECTED],
            document__isnull=False,
            final_labels__isnull=False,
        )
        .select_related("document", "reviewed_by")
        .order_by("document_id", "-reviewed_at", "-created_at")
    )


def get_approved_news_labels():
    return (
        ClassificationProposal.objects.filter(
            status__in=[ClassificationProposal.Status.APPROVED, ClassificationProposal.Status.CORRECTED],
            news_article__isnull=False,
            final_labels__isnull=False,
        )
        .select_related("news_article", "reviewed_by")
        .order_by("news_article_id", "-reviewed_at", "-created_at")
    )


def get_latest_approved_document_labels():
    latest = {}
    for proposal in get_approved_document_labels():
        latest.setdefault(proposal.document_id, proposal)
    return list(latest.values())


def get_latest_approved_news_labels():
    latest = {}
    for proposal in get_approved_news_labels():
        latest.setdefault(proposal.news_article_id, proposal)
    return list(latest.values())
