from django.db import transaction
from django.db.models import Q

from .models import PARTY_MAX_MEMBERS, Friendship, Party, PartyMembership


class SocialError(Exception):
    """Raised for any invalid client action — caught by the view/consumer
    and surfaced as a 400 / error message rather than a 500."""


# --- Friends ---

def _friend_pair_q(user_a, user_b) -> Q:
    return Q(from_user=user_a, to_user=user_b) | Q(from_user=user_b, to_user=user_a)


def are_friends(user_a, user_b) -> bool:
    return Friendship.objects.filter(_friend_pair_q(user_a, user_b), status=Friendship.Status.ACCEPTED).exists()


def send_friend_request(from_user, to_user) -> Friendship:
    if from_user.id == to_user.id:
        raise SocialError("O'zingizga do'stlik so'rovi yubora olmaysiz.")
    if Friendship.objects.filter(_friend_pair_q(from_user, to_user)).exists():
        raise SocialError("Bu foydalanuvchi bilan allaqachon do'stlik so'rovi mavjud.")
    return Friendship.objects.create(from_user=from_user, to_user=to_user)


def respond_to_friend_request(friendship: Friendship, responder, accept: bool) -> Friendship:
    if friendship.to_user_id != responder.id:
        raise SocialError("Bu so'rovga faqat qabul qiluvchi javob bera oladi.")
    if friendship.status != Friendship.Status.PENDING:
        raise SocialError("Bu so'rov allaqachon ko'rib chiqilgan.")
    friendship.status = Friendship.Status.ACCEPTED if accept else Friendship.Status.DECLINED
    friendship.save(update_fields=["status"])
    return friendship


# --- Party ---
# No separate "invitation" model: a leader invites a friend by directly
# adding them (must already be mutual friends) — simpler than a second
# request/response flow, matches "quick invite to my party" UX elsewhere.

def create_party(leader) -> Party:
    if PartyMembership.objects.filter(user=leader).exists():
        raise SocialError("Siz allaqachon bir partiyadasiz.")
    party = Party.objects.create(leader=leader)
    PartyMembership.objects.create(party=party, user=leader)
    return party


def invite_to_party(party: Party, inviter, invitee) -> PartyMembership:
    if party.leader_id != inviter.id:
        raise SocialError("Faqat partiya lideri taklif qila oladi.")
    if party.status != Party.Status.OPEN:
        raise SocialError("Partiya navbatda yoki tarqatilgan — taklif qilib bo'lmaydi.")
    if not are_friends(inviter, invitee):
        raise SocialError("Faqat do'stlaringizni partiyaga taklif qila olasiz.")
    if PartyMembership.objects.filter(user=invitee).exists():
        raise SocialError("Bu foydalanuvchi allaqachon boshqa partiyada.")
    if party.member_count >= PARTY_MAX_MEMBERS:
        raise SocialError(f"Partiya to'la (maksimal {PARTY_MAX_MEMBERS} kishi).")
    return PartyMembership.objects.create(party=party, user=invitee)


def leave_party(party: Party, user) -> None:
    with transaction.atomic():
        deleted, _ = PartyMembership.objects.filter(party=party, user=user).delete()
        if not deleted:
            raise SocialError("Siz bu partiya a'zosi emassiz.")
        if party.leader_id == user.id:
            # Leader leaving disbands the party outright rather than
            # silently reassigning leadership.
            party.status = Party.Status.DISBANDED
            party.save(update_fields=["status"])
            PartyMembership.objects.filter(party=party).delete()


def kick_from_party(party: Party, leader, target_user) -> None:
    if party.leader_id != leader.id:
        raise SocialError("Faqat partiya lideri a'zoni chiqara oladi.")
    if target_user.id == leader.id:
        raise SocialError("O'zingizni chiqarib bo'lmaydi — partiyadan chiqish uchun 'leave' dan foydalaning.")
    deleted, _ = PartyMembership.objects.filter(party=party, user=target_user).delete()
    if not deleted:
        raise SocialError("Bu foydalanuvchi partiya a'zosi emas.")
