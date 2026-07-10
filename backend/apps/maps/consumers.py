from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings

from apps.matchmaking.queue_store import DEFAULT_QUEUE_KEY, queue_store

from .models import MapVeto
from .services import VetoError, apply_ban


class MapVetoConsumer(AsyncJsonWebsocketConsumer):
    """FACEIT-style map veto (spec: two captains alternate bans until one
    map remains). Only the two designated captains connect here; the rest
    of the match's participants stay on their existing /ws/queue/ socket
    and receive the final map_decided push there (see
    apps.matchmaking.queue_store's channel-name registry).
    """

    async def connect(self):
        self.veto_id = self.scope["url_route"]["kwargs"]["veto_id"]
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        veto = await database_sync_to_async(self._get_veto)(self.veto_id)
        if veto is None or user.id not in (veto.captain_a_id, veto.captain_b_id):
            await self.close(code=4003)
            return

        self.group_name = f"map_veto_{self.veto_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self._broadcast_state(veto)

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if content.get("type") != "ban_map":
            return

        user = self.scope["user"]
        map_id = content.get("map_id")
        veto = await database_sync_to_async(self._get_veto)(self.veto_id)
        if veto is None:
            return

        try:
            veto = await database_sync_to_async(apply_ban)(veto, user, map_id)
        except VetoError as exc:
            await self.send_json({"type": "veto_error", "detail": str(exc)})
            return

        await self._broadcast_state(veto)
        if veto.status == MapVeto.Status.COMPLETED:
            await self._push_map_decided(veto)

    def _get_veto(self, veto_id):
        return (
            MapVeto.objects.select_related(
                "captain_a", "captain_b", "picked_map", "match", "match__assigned_server"
            )
            .filter(id=veto_id)
            .first()
        )

    def _remaining_maps(self, veto):
        return [{"id": m.id, "name": m.name} for m in veto.available_maps]

    def _participant_user_ids(self, veto):
        return [str(uid) for uid in veto.match.participants.values_list("user_id", flat=True)]

    async def _broadcast_state(self, veto):
        remaining = await database_sync_to_async(self._remaining_maps)(veto)
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "veto.update",
                "veto_id": veto.id,
                "remaining_maps": remaining,
                "turn": veto.turn,
                "status": veto.status,
                "picked_map": veto.picked_map.name if veto.picked_map else None,
            },
        )

    async def veto_update(self, event):
        await self.send_json({k: v for k, v in event.items() if k != "type"} | {"type": "veto_update"})

    async def _push_map_decided(self, veto):
        participant_ids = await database_sync_to_async(self._participant_user_ids)(veto)
        server = veto.match.assigned_server
        payload = {
            "type": "map_decided",
            "match_id": veto.match_id,
            "map_name": veto.picked_map.name,
            "server_host": server.host if server else settings.GAME_SERVER_HOST,
            "server_port": server.port if server else settings.GAME_SERVER_PORT,
        }
        for user_id in participant_ids:
            channel_name = await database_sync_to_async(queue_store.get_channel)(
                DEFAULT_QUEUE_KEY, user_id
            )
            if channel_name:
                await self.channel_layer.send(channel_name, {**payload, "type": "map.decided"})
