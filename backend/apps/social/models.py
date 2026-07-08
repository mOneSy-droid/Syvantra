from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel

PARTY_MAX_MEMBERS = 5  # matches a 5v5 team side


class Friendship(TimeStampedModel):
    """Directional friend request (spec: "Do'stlar" — FACEIT-style friends
    list, no voice — see apps.social app docstring). `from_user` is the
    requester; `status` flips to accepted/declined once `to_user` responds,
    or blocked to silently stop future requests either direction.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        BLOCKED = "blocked", "Blocked"

    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="friend_requests_sent", on_delete=models.CASCADE
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, related_name="friend_requests_received", on_delete=models.CASCADE
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["from_user", "to_user"], name="unique_friendship_direction"),
        ]

    def __str__(self):
        return f"{self.from_user.nickname} -> {self.to_user.nickname} ({self.status})"


class Party(TimeStampedModel):
    """Group-queue unit (spec: "party" — FACEIT-style, no voice; CS2's own
    in-game voice covers that). Matchmaking keeps a party's members on the
    same team — see apps.matchmaking.services.form_match.
    """

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_QUEUE = "in_queue", "In queue"
        DISBANDED = "disbanded", "Disbanded"

    leader = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="led_parties", on_delete=models.CASCADE)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)

    def __str__(self):
        return f"Party #{self.pk} (leader {self.leader.nickname})"

    @property
    def member_count(self):
        return self.memberships.count()


class PartyMembership(models.Model):
    party = models.ForeignKey(Party, related_name="memberships", on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="party_membership", on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # One active party per user at a time — mirrors
            # apps.clans.models.ClanMembership's one_clan_per_user constraint.
            models.UniqueConstraint(fields=["user"], name="one_party_per_user"),
        ]

    def __str__(self):
        return f"{self.user.nickname} in party #{self.party_id}"


class PartyChatMessage(models.Model):
    party = models.ForeignKey(Party, related_name="chat_messages", on_delete=models.CASCADE)
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, related_name="party_messages_sent", on_delete=models.CASCADE)
    message = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender.nickname}: {self.message[:40]}"
