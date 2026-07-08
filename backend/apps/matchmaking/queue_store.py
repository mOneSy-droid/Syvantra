"""
Queue membership storage (spec §Bosqich 4: "Redis'da navbat holatini
saqlash"). Uses a real Redis SET when REDIS_URL is configured; falls back
to an in-process set for the zero-dependency dev environment (single
`runserver` process + InMemoryChannelLayer — same constraint, so this is
consistent with the rest of the dev fallback story, not a separate hack).
"""
from django.conf import settings

# Shared with apps.maps.consumers (MapVetoConsumer needs to reach match
# participants' existing queue sockets for the final map_decided push).
DEFAULT_QUEUE_KEY = "syvantra:queue:default"


class QueueStore:
    def __init__(self):
        self._redis_client = None
        self._local_sets: dict[str, set[str]] = {}
        # user_id -> channel_name, per queue_key — lets the consumer target
        # a match_found/anticheat.blocked message at one specific socket
        # instead of always group_send-ing to everyone in the queue group.
        self._local_channels: dict[str, dict[str, str]] = {}
        # user_id -> party_id, per queue_key — lets form_match keep a
        # party's members on the same team (spec: "party" queues together).
        self._local_parties: dict[str, dict[str, str]] = {}
        if settings.REDIS_URL:
            import redis

            self._redis_client = redis.from_url(settings.REDIS_URL)

    def add(self, queue_key: str, member: str) -> None:
        if self._redis_client:
            self._redis_client.sadd(queue_key, member)
        else:
            self._local_sets.setdefault(queue_key, set()).add(member)

    def remove(self, queue_key: str, member: str) -> None:
        if self._redis_client:
            self._redis_client.srem(queue_key, member)
        else:
            self._local_sets.get(queue_key, set()).discard(member)

    def count(self, queue_key: str) -> int:
        if self._redis_client:
            return self._redis_client.scard(queue_key)
        return len(self._local_sets.get(queue_key, set()))

    def members(self, queue_key: str) -> set:
        if self._redis_client:
            return {m.decode() for m in self._redis_client.smembers(queue_key)}
        return set(self._local_sets.get(queue_key, set()))

    def clear(self, queue_key: str) -> None:
        if self._redis_client:
            self._redis_client.delete(queue_key)
        else:
            self._local_sets.pop(queue_key, None)

    def set_channel(self, queue_key: str, member: str, channel_name: str) -> None:
        if self._redis_client:
            self._redis_client.hset(f"{queue_key}:channels", member, channel_name)
        else:
            self._local_channels.setdefault(queue_key, {})[member] = channel_name

    def get_channel(self, queue_key: str, member: str) -> str | None:
        if self._redis_client:
            value = self._redis_client.hget(f"{queue_key}:channels", member)
            return value.decode() if value else None
        return self._local_channels.get(queue_key, {}).get(member)

    def remove_channel(self, queue_key: str, member: str) -> None:
        if self._redis_client:
            self._redis_client.hdel(f"{queue_key}:channels", member)
        else:
            self._local_channels.get(queue_key, {}).pop(member, None)

    def set_party(self, queue_key: str, member: str, party_id: str) -> None:
        if self._redis_client:
            self._redis_client.hset(f"{queue_key}:parties", member, party_id)
        else:
            self._local_parties.setdefault(queue_key, {})[member] = party_id

    def get_party(self, queue_key: str, member: str) -> str | None:
        if self._redis_client:
            value = self._redis_client.hget(f"{queue_key}:parties", member)
            return value.decode() if value else None
        return self._local_parties.get(queue_key, {}).get(member)

    def remove_party(self, queue_key: str, member: str) -> None:
        if self._redis_client:
            self._redis_client.hdel(f"{queue_key}:parties", member)
        else:
            self._local_parties.get(queue_key, {}).pop(member, None)


queue_store = QueueStore()
