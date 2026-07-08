from django.urls import path

from . import views

urlpatterns = [
    path("overlay/matches/<int:pk>/", views.OverlayMatchDataView.as_view(), name="overlay-match-data"),
    path("overlay/matches/<int:pk>/embed/", views.overlay_embed_view, name="overlay-match-embed"),
]
