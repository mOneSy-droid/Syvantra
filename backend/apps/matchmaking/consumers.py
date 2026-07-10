import asyncio

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings

from apps.maps.services import start_veto

from .queue_store import DEFAULT_QUEUE_KEY, queue_store
from .services import (
    form_match,
    form_solo_test_match,
    get_active_party_id,
    run_anticheat_gate,
)

# Serializes the "check count -> pull members -> remove -> form match"
# critical section across concurrent connect() calls. Without this, two
# sockets connecting within the same event-loop tick can both observe
# count >= match_size before either removes anyone, racing each other into
# forming overlapping/partial matches. A single asyncio.Lock is enough for
# this dev/single-process deployment (daphne --noreload, in-memory channel
# layer) — same scope limitation as the rest of QueueStore's in-memory
# fallback; a multi-worker Redis deployment would need a distributed lock.
_match_formation_lock = asyncio.Lock()


class QueueConsumer(AsyncJsonWebsocketConsumer):
    """Matchmaking queue (spec §Bosqich 4 MVP): joins a shared group,
    reports live queue size, and forms a match once MATCHMAKING_QUEUE_SIZE
    players are pooled. Real ELO-balanced matchmaking (spec §Bosqich 6
    onward) is a separate concern layered on top later — this stage is
    deliberately the "simple pool first" version the doc asks for.

    Match formation (spec: FACEIT-style pre-match anti-cheat + map veto):
    every candidate is anti-cheat-checked before anyone gets match_found;
    a flagged player is suspended and excluded rather than handed a
    server address. A full clean roster is split into two teams with a
    map veto (see apps.maps) deciding the map — server info is only sent
    once that veto completes (apps.maps.consumers pushes it directly to
    this consumer's channel via the shared queue_store channel registry).
    """

    QUEUE_KEY = DEFAULT_QUEUE_KEY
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
        await database_sync_to_async(queue_store.set_channel)(self.QUEUE_KEY, self.user_id, self.channel_name)
        party_id = await database_sync_to_async(get_active_party_id)(user)
        if party_id:
            await database_sync_to_async(queue_store.set_party)(self.QUEUE_KEY, self.user_id, party_id)
        await self._broadcast_queue_state()

    async def disconnect(self, code):
        if hasattr(self, "user_id"):
            await database_sync_to_async(queue_store.remove)(self.QUEUE_KEY, self.user_id)
            await database_sync_to_async(queue_store.remove_channel)(self.QUEUE_KEY, self.user_id)
            await database_sync_to_async(queue_store.remove_party)(self.QUEUE_KEY, self.user_id)
            await self.channel_layer.group_discard(self.GROUP_NAME, self.channel_name)
            await self._broadcast_queue_state()

    async def receive_json(self, content, **kwargs):
        # Real-time ping: client sends {"type": "ping", "t": <ts>}, we echo
        # it straight back so the client can measure RTT itself (spec:
        # "har bir foydalanuvchining pingi ... real vaqtda hisoblanishi").
        if content.get("type") == "ping":
            await self.send_json({"type": "pong", "t": content.get("t")})

    async def _broadcast_queue_state(self):
        count = await database_sync_to_async(queue_store.count)(self.QUEUE_KEY)
        await self.channel_layer.group_send(
            self.GROUP_NAME, {"type": "queue.update", "count": count}
        )

        match_size = settings.MATCHMAKING_QUEUE_SIZE
        if count < match_size:
            return

        async with _match_formation_lock:
            # Re-check inside the lock: another connect() may have already
            # drained the queue while we were waiting for it.
            count = await database_sync_to_async(queue_store.count)(self.QUEUE_KEY)
            if count < match_size:
                return

            members = await database_sync_to_async(queue_store.members)(self.QUEUE_KEY)
            selected = list(members)[:match_size]
            for member_id in selected:
                await database_sync_to_async(queue_store.remove)(self.QUEUE_KEY, member_id)

            await self._form_match_from_selected(selected)

    async def _form_match_from_selected(self, selected: list[str]) -> None:
        if not selected:
            return

        cleared_ids, blocked_ids = await database_sync_to_async(run_anticheat_gate)(selected)

        for user_id in blocked_ids:
            await self._send_to_user(user_id, {"type": "anticheat.blocked"})
            await self._send_to_user(user_id, {"type": "queue.kick"})
            await database_sync_to_async(queue_store.remove_channel)(self.QUEUE_KEY, user_id)

        if blocked_ids:
            # Never form a partial match — the cleared players go back
            # into the pool and get picked up on the next cycle instead.
            for user_id in cleared_ids:
                await database_sync_to_async(queue_store.add)(self.QUEUE_KEY, user_id)
            return

        if len(cleared_ids) < 2:
            # Degenerate/dev-testing case (MATCHMAKING_QUEUE_SIZE < 2): no
            # way to form two teams with distinct captains for a veto —
            # preserve the original direct-handout solo test flow.
            match = await database_sync_to_async(form_solo_test_match)(cleared_ids)
            server = match.assigned_server
            for user_id in cleared_ids:
                await self._send_to_user(user_id, {
                    "type": "match.found",
                    "match_id": match.id,
                    "player_ids": cleared_ids,
                    "map_name": match.map_name,
                    "server_host": server.host if server else settings.GAME_SERVER_HOST,
                    "server_port": server.port if server else settings.GAME_SERVER_PORT,
                })
            return

        party_groups = {}
        for user_id in cleared_ids:
            party_id = await database_sync_to_async(queue_store.get_party)(self.QUEUE_KEY, user_id)
            if party_id:
                party_groups[user_id] = party_id

        formed = await database_sync_to_async(form_match)(cleared_ids, "5v5 Competitive", party_groups)
        veto = await database_sync_to_async(start_veto)(formed.match, formed.captain_a, formed.captain_b)
        for user_id in cleared_ids:
            await self._send_to_user(user_id, {
                "type": "match.found",
                "match_id": formed.match.id,
                "team_a": formed.team_a_ids,
                "team_b": formed.team_b_ids,
                "captain_a_id": str(formed.captain_a.id),
                "captain_b_id": str(formed.captain_b.id),
                "veto_id": veto.id,
            })

    async def _send_to_user(self, user_id: str, event: dict) -> None:
        channel_name = await database_sync_to_async(queue_store.get_channel)(self.QUEUE_KEY, user_id)
        if channel_name:
            await self.channel_layer.send(channel_name, event)

    async def queue_update(self, event):
        await self.send_json({"type": "queue_update", "players_in_queue": event["count"]})

    async def match_found(self, event):
        await self.send_json({**{k: v for k, v in event.items() if k != "type"}, "type": "match_found"})

    async def map_decided(self, event):
        await self.send_json({**{k: v for k, v in event.items() if k != "type"}, "type": "map_decided"})

    async def anticheat_blocked(self, event):
        await self.send_json({"type": "anticheat_blocked"})

    async def queue_kick(self, event):
        await self.close(code=4003)
