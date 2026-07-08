from channels.generic.websocket import AsyncJsonWebsocketConsumer


class SpectatorConsumer(AsyncJsonWebsocketConsumer):
    """Spectator channel (spec §Bosqich 10) — one group per match. Anyone
    can watch (spectating is public), the win-probability numbers arrive
    via apps.realtime.services.push_win_probability, which is called from
    wherever match round-state updates originate (CS2 GSI webhook / test
    harness / management command in this environment)."""

    async def connect(self):
        self.match_id = self.scope["url_route"]["kwargs"]["match_id"]
        self.group_name = f"spectate_match_{self.match_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        pass

    async def win_probability_update(self, event):
        await self.send_json({
            "type": "win_probability_update",
            "round_number": event["round_number"],
            "team_a_probability": event["team_a_probability"],
        })
