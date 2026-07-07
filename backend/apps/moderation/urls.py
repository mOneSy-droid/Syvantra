from django.urls import path

from . import views

app_name = "moderation"

urlpatterns = [
    path("review-queue/", views.review_queue, name="review-queue"),
    path("investigation/<int:user_id>/", views.investigation_report, name="investigation-report"),
    path("live-monitoring/", views.live_monitoring, name="live-monitoring"),
    path("live-monitoring/<int:match_id>/spectate/<int:user_id>/", views.spectate_player, name="spectate-player"),
]
