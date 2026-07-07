from apps.matchmaking.routing import websocket_urlpatterns as matchmaking_ws
from apps.realtime.routing import websocket_urlpatterns as realtime_ws

websocket_urlpatterns = matchmaking_ws + realtime_ws
