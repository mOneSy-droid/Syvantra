from django.urls import path

from . import views

urlpatterns = [
    # Primary paths per spec §Bosqich 7:
    path("matches/history/", views.MatchHistoryView.as_view(), name="match-history"),
    path("matches/<int:pk>/detail/", views.MatchDetailView.as_view(), name="match-detail"),
    path("matches/<int:pk>/highlights/", views.MatchHighlightsView.as_view(), name="match-highlights"),
    path("highlights/recent/", views.RecentHighlightsView.as_view(), name="highlights-recent"),
    path("leaderboard/", views.LeaderboardView.as_view(), name="leaderboard"),
    # Aliases matching the shorter paths client.ts's code comments reference
    # (`/matches?page=`, `/matches/{id}`) so either URL style works.
    path("matches/", views.MatchHistoryView.as_view(), name="match-history-alias"),
    path("matches/<int:pk>/", views.MatchDetailView.as_view(), name="match-detail-alias"),
]
