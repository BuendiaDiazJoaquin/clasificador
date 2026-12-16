from django.urls import path

from . import views

app_name = "news"

urlpatterns = [
    path("", views.news_list, name="list"),
    path("submit/", views.news_submit, name="submit"),
    path("<int:pk>/", views.news_detail, name="detail"),
]
