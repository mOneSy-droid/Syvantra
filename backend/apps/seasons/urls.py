from django.urls import path

from . import views

urlpatterns = [
    path("seasons/active/", views.ActiveSeasonView.as_view(), name="season-active"),
    path("seasons/active/my-progress/", views.MySeasonProgressView.as_view(), name="season-my-progress"),
]
