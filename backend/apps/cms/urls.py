from django.urls import path

from .views import ActiveBannersView

urlpatterns = [
    path("banners/active/", ActiveBannersView.as_view(), name="banners-active"),
]
