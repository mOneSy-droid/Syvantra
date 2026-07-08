from django.urls import path

from .views import ActiveBannersView, ActiveSponsorsView

urlpatterns = [
    path("banners/active/", ActiveBannersView.as_view(), name="banners-active"),
    path("sponsors/active/", ActiveSponsorsView.as_view(), name="sponsors-active"),
]
