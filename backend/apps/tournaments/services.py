import math

from .models import BracketMatch, Tournament


def generate_single_elimination_bracket(tournament: Tournament) -> list[BracketMatch]:
    """Pure-ish bracket generator (spec §Bosqich 8: "oddiy versiyadan
    boshlash" — single-elimination first, double-elimination is a later
    extension). Pads the field to the next power of two with byes, which
    auto-resolve immediately, then creates empty shells for every
    subsequent round so `record_result` has somewhere to propagate a
    winner into.
    """
    registrations = list(tournament.registrations.all())
    if len(registrations) < 2:
        raise ValueError("At least 2 registrations are required to generate a bracket.")

    # Wipe any previous bracket for this tournament (idempotent regeneration).
    BracketMatch.objects.filter(tournament=tournament).delete()

    bracket_size = 2 ** math.ceil(math.log2(len(registrations)))
    slots = registrations + [None] * (bracket_size - len(registrations))

    total_rounds = int(math.log2(bracket_size))
    rounds: dict[int, list[BracketMatch]] = {}

    round1 = []
    for slot_index in range(bracket_size // 2):
        # Mirrored seeding (slot i vs slot size-1-i) rather than adjacent
        # pairing: since byes = bracket_size - n is always < bracket_size/2,
        # this guarantees every bye lands opposite a real registration
        # instead of two byes ever landing in the same match.
        a, b = slots[slot_index], slots[bracket_size - 1 - slot_index]
        bm = BracketMatch.objects.create(
            tournament=tournament, round_number=1, slot_number=slot_index, team_a=a, team_b=b
        )
        if a and not b:
            bm.winner = a
            bm.save(update_fields=["winner"])
        elif b and not a:
            bm.winner = b
            bm.save(update_fields=["winner"])
        round1.append(bm)
    rounds[1] = round1

    for round_number in range(2, total_rounds + 1):
        count = bracket_size // (2 ** round_number)
        rounds[round_number] = [
            BracketMatch.objects.create(tournament=tournament, round_number=round_number, slot_number=i)
            for i in range(count)
        ]

    # Propagate any round-1 byes forward.
    for bm in round1:
        if bm.winner_id:
            _advance_winner(tournament, bm)

    return [bm for row in rounds.values() for bm in row]


def _advance_winner(tournament: Tournament, bracket_match: BracketMatch) -> None:
    if not bracket_match.winner_id:
        return
    next_round = bracket_match.round_number + 1
    next_slot = bracket_match.slot_number // 2
    next_bm = BracketMatch.objects.filter(
        tournament=tournament, round_number=next_round, slot_number=next_slot
    ).first()
    if not next_bm:
        return  # bracket_match was the final

    if bracket_match.slot_number % 2 == 0:
        next_bm.team_a = bracket_match.winner
    else:
        next_bm.team_b = bracket_match.winner
    next_bm.save(update_fields=["team_a", "team_b"])


def record_bracket_result(bracket_match: BracketMatch, winner_registration) -> None:
    bracket_match.winner = winner_registration
    bracket_match.save(update_fields=["winner"])
    _advance_winner(bracket_match.tournament, bracket_match)
