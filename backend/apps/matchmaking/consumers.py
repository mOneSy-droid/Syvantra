from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .queue_store import queue_store


class QueueConsumer(AsyncJsonWebsocketConsumer):
    """Matchmaking queue (spec §Bosqich 4 MVP): joins a shared group,
    reports live queue size, and fires match_found once MATCH_SIZE players
    are pooled. Real ELO-balanced matchmaking (spec §Bosqich 6 onward) is a
    separate concern layered on top later — this stage is deliberately the
    "simple pool first" version the doc asks for.
    """

    MATCH_SIZE = 10
    QUEUE_KEY = "syvantra:queue:default"
    GROUP_NAME = "queue_default"

    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        self.user_id = str(user.id)
        await self.channel_layer.group_add(self.GROUP_NAME, self.channel_name)
        await self.accept()
        await database_sync_to_async(queue_store.add)(self.QUEUE_KEY, self.user_id)
        await self._broadcast_queue_state()

    async def disconnect(self, code):
        if hasattr(self, "user_id"):
            await database_sync_to_async(queue_store.remove)(self.QUEUE_KEY, self.user_id)
            await self.channel_layer.group_discard(self.GROUP_NAME, self.channel_name)
            await self._broadcast_queue_state()

    async def receive_json(self, content, **kwargs):
        # No client->server queue commands needed yet (leave = disconnect).
        pass

    async def _broadcast_queue_state(self):
        count = await database_sync_to_async(queue_store.count)(self.QUEUE_KEY)
        await self.channel_layer.group_send(
            self.GROUP_NAME, {"type": "queue.update", "count": count}
        )
        if count >= self.MATCH_SIZE:
            members = await database_sync_to_async(queue_store.members)(self.QUEUE_KEY)
            selected = list(members)[: self.MATCH_SIZE]
            for member_id in selected:
                await database_sync_to_async(queue_store.remove)(self.QUEUE_KEY, member_id)
            await self.channel_layer.group_send(
                self.GROUP_NAME, {"type": "match.found", "player_ids": selected}
            )

    async def queue_update(self, event):
        await self.send_json({"type": "queue_update", "players_in_queue": event["count"]})

    async def match_found(self, event):
        await self.send_json({"type": "match_found", "player_ids": event["player_ids"]})
