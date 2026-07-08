from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import PartyChatMessage, PartyMembership


class PartyConsumer(AsyncJsonWebsocketConsumer):
    """Real-time party chat + membership updates (spec: "Do'stlar/party" —
    text only, CS2's own in-game voice covers voice chat). One group per
    party; REST (apps.social.views.PartyViewSet) handles join/leave/kick,
    this consumer just broadcasts the result plus live chat messages.
    """

    async def connect(self):
        self.party_id = self.scope["url_route"]["kwargs"]["party_id"]
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        is_member = await database_sync_to_async(
            PartyMembership.objects.filter(party_id=self.party_id, user=user).exists
        )()
        if not is_member:
            await self.close(code=4003)
            return

        self.user = user
        self.group_name = f"party_{self.party_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        if content.get("type") != "chat_message":
            return
        text = (content.get("message") or "").strip()[:500]
        if not text:
            return

        is_member = await database_sync_to_async(
            PartyMembership.objects.filter(party_id=self.party_id, user=self.user).exists
        )()
        if not is_member:
            await self.close(code=4003)
            return

        message = await database_sync_to_async(PartyChatMessage.objects.create)(
            party_id=self.party_id, sender=self.user, message=text
        )
        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "chat.message",
                "id": message.id,
                "sender_id": str(self.user.id),
                "sender_nickname": self.user.nickname,
                "message": text,
                "created_at": message.created_at.isoformat(),
            },
        )

    async def chat_message(self, event):
        await self.send_json({k: v for k, v in event.items() if k != "type"} | {"type": "chat_message"})

    async def party_update(self, event):
        """Triggered by apps.social.views (REST invite/leave/kick) via
        group_send — see apps.social.services callers."""
        await self.send_json({k: v for k, v in event.items() if k != "type"} | {"type": "party_update"})
