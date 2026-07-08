"""
WebSocket auth for Channels. Browsers can't set an Authorization header on
a WebSocket handshake, so the frontend passes the JWT as a query param
(`ws://.../ws/queue/?token=...`) — a standard, widely-used pattern for
JWT + Channels. Falls back to AnonymousUser on any failure; consumers are
responsible for rejecting unauthenticated connections.
"""
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def _get_user_from_token(token: str):
    from apps.accounts.models import User

    try:
        validated = AccessToken(token)
        return User.objects.get(id=validated["user_id"])
    except (TokenError, KeyError, User.DoesNotExist):
        return AnonymousUser()


class JWTAuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        query_params = parse_qs((scope.get("query_string") or b"").decode())
        token = query_params.get("token", [None])[0]
        scope["user"] = await _get_user_from_token(token) if token else AnonymousUser()
        return await self.app(scope, receive, send)


def JWTAuthMiddlewareStack(app):
    return JWTAuthMiddleware(app)
