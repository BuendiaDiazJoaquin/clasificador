from django.urls import path

from . import views

app_name = "reviews"

urlpatterns = [
    path("", views.review_queue, name="queue"),
    path("proposals/<int:pk>/", views.proposal_detail, name="detail"),
    path("documents/<int:pk>/generate/", views.generate_document_review, name="generate_document"),
    path("news/<int:pk>/generate/", views.generate_news_review, name="generate_news"),
    path("proposals/<int:pk>/approve/", views.approve, name="approve"),
    path("proposals/<int:pk>/reject/", views.reject, name="reject"),
    path("proposals/<int:pk>/correct/", views.correct, name="correct"),
]
