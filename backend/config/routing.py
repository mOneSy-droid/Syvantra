from apps.maps.routing import websocket_urlpatterns as maps_ws
from apps.matchmaking.routing import websocket_urlpatterns as matchmaking_ws
from apps.realtime.routing import websocket_urlpatterns as realtime_ws
from apps.social.routing import websocket_urlpatterns as social_ws

websocket_urlpatterns = matchmaking_ws + maps_ws + realtime_ws + social_ws
