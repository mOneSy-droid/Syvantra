from django.db import transaction

from apps.matches.models import Match

from .models import MapBanAction, MapPool, MapVeto


class VetoError(Exception):
    """Raised for any invalid client action (wrong turn, map already
    banned, veto already completed) — caught by MapVetoConsumer and
    surfaced as a `veto_error` message rather than closing the socket."""


def start_veto(match: Match, captain_a, captain_b) -> MapVeto:
    if MapPool.objects.filter(is_active=True).count() < 2:
        raise VetoError("Faol xaritalar soni yetarli emas (kamida 2 ta kerak).")
    return MapVeto.objects.create(match=match, captain_a=captain_a, captain_b=captain_b)


def apply_ban(veto: MapVeto, captain, map_id: int) -> MapVeto:
    if veto.status != MapVeto.Status.IN_PROGRESS:
        raise VetoError("Bu veto allaqachon yakunlangan.")

    expected_captain_id = veto.captain_a_id if veto.turn == MapVeto.Turn.A else veto.captain_b_id
    if captain.id != expected_captain_id:
        raise VetoError("Hozir sizning navbatingiz emas.")

    try:
        map_obj = veto.available_maps.get(id=map_id)
    except MapPool.DoesNotExist:
        raise VetoError("Bu xarita allaqachon ban qilingan yoki mavjud emas.")

    with transaction.atomic():
        order = veto.ban_actions.count() + 1
        MapBanAction.objects.create(veto=veto, map=map_obj, banned_by=captain, order=order)

        remaining = list(veto.available_maps)
        if len(remaining) == 1:
            veto.picked_map = remaining[0]
            veto.status = MapVeto.Status.COMPLETED
            veto.match.map_name = veto.picked_map.name
            veto.match.status = Match.Status.IN_PROGRESS
            veto.match.save(update_fields=["map_name", "status"])
        else:
            veto.turn = MapVeto.Turn.B if veto.turn == MapVeto.Turn.A else MapVeto.Turn.A
        veto.save(update_fields=["turn", "picked_map", "status"])

    return veto
