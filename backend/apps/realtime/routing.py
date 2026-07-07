from django.urls import re_path

from .consumers import SpectatorConsumer

websocket_urlpatterns = [
    re_path(r"^ws/spectate/(?P<match_id>\d+)/$", SpectatorConsumer.as_asgi()),
]
