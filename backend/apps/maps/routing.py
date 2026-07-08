from django.urls import re_path

from .consumers import MapVetoConsumer

websocket_urlpatterns = [
    re_path(r"^ws/map-veto/(?P<veto_id>\d+)/$", MapVetoConsumer.as_asgi()),
]
