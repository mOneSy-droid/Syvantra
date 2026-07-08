from rest_framework.routers import DefaultRouter

from django.urls import path

from .views import (
    FriendListView,
    FriendRemoveView,
    FriendRequestListView,
    FriendRequestRespondView,
    PartyViewSet,
)

router = DefaultRouter()
router.register("parties", PartyViewSet, basename="party")

urlpatterns = [
    path("friends/", FriendListView.as_view(), name="friend-list"),
    path("friends/requests/", FriendRequestListView.as_view(), name="friend-request-list"),
    path("friends/requests/<int:friendship_id>/respond/", FriendRequestRespondView.as_view(), name="friend-request-respond"),
    path("friends/<int:friendship_id>/", FriendRemoveView.as_view(), name="friend-remove"),
] + router.urls
