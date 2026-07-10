from rest_framework.routers import DefaultRouter

from .views import ClanChallengeViewSet, ClanJoinRequestViewSet, ClanViewSet

router = DefaultRouter()
router.register("clans", ClanViewSet, basename="clan")
router.register("clan-join-requests", ClanJoinRequestViewSet, basename="clan-join-request")
router.register("clan-challenges", ClanChallengeViewSet, basename="clan-challenge")

urlpatterns = router.urls
