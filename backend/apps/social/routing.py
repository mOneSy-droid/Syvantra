from django.urls import re_path

from .consumers import PartyConsumer

websocket_urlpatterns = [
    re_path(r"^ws/party/(?P<party_id>\d+)/$", PartyConsumer.as_asgi()),
]
