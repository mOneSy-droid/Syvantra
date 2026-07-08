"""
Pure ELO math — deliberately free of Django/Celery imports (per the spec
doc's own instruction: "Hisoblash logikasi alohida, test qilinadigan pure
function sifatida yozilsin"). This makes it trivially unit-testable and
importable from apps.accounts (for the rankName property) without any risk
of circular app-loading imports.
"""
import math
from dataclasses import dataclass

NEW_PLAYER_MATCH_THRESHOLD = 30
K_FACTOR_NEW = 40
K_FACTOR_EXPERIENCED = 20

MVP_BONUS = 5
WIN_STREAK_BONUS_PER_WIN = 1
WIN_STREAK_BONUS_CAP = 5
LOW_ELO_LOSS_FLOOR = -5
LOW_ELO_THRESHOLD = 1000


def k_factor_for(matches_played: int) -> int:
    return K_FACTOR_NEW if matches_played < NEW_PLAYER_MATCH_THRESHOLD else K_FACTOR_EXPERIENCED


def expected_score(player_elo: int, opponent_elo: int) -> float:
    return 1.0 / (1.0 + math.pow(10, (opponent_elo - player_elo) / 400.0))


@dataclass(frozen=True)
class EloResult:
    winner_delta: int
    loser_delta: int


def compute_elo(
    winner_elo: int,
    loser_elo: int,
    winner_k: int,
    loser_k: int,
    winner_is_mvp: bool = False,
    winner_win_streak: int = 0,
) -> EloResult:
    """Standard ELO exchange + spec-mandated bonuses/protections:
    - variable K-factor (caller supplies, see k_factor_for)
    - MVP bonus for the winner
    - win-streak bonus (capped) for the winner
    - low-ELO "lose protection" floor so newer/weaker players don't get
      crushed by a single bad match
    """
    exp_winner = expected_score(winner_elo, loser_elo)
    exp_loser = 1.0 - exp_winner

    winner_delta = winner_k * (1 - exp_winner)
    loser_delta = loser_k * (0 - exp_loser)

    if winner_win_streak > 0:
        winner_delta += min(winner_win_streak, WIN_STREAK_BONUS_CAP) * WIN_STREAK_BONUS_PER_WIN
    if winner_is_mvp:
        winner_delta += MVP_BONUS

    if loser_elo < LOW_ELO_THRESHOLD:
        loser_delta = max(loser_delta, LOW_ELO_LOSS_FLOOR)

    return EloResult(winner_delta=round(winner_delta), loser_delta=round(loser_delta))


# --- Rank tiers (spec §Bosqich 5: Rookie/Silver/Gold/Master/Elite/Legend) ---
RANK_TIERS = [
    (0, "Rookie"),
    (1000, "Silver"),
    (1500, "Gold"),
    (2000, "Master"),
    (2500, "Elite"),
    (3000, "Legend"),
]
_SUB_TIER_NUMERALS = ["I", "II", "III", "IV", "V"]


def elo_to_rank(elo: int) -> str:
    tier_name = RANK_TIERS[0][1]
    tier_floor = RANK_TIERS[0][0]
    tier_ceiling = RANK_TIERS[1][0]
    for i, (threshold, name) in enumerate(RANK_TIERS):
        if elo >= threshold:
            tier_name = name
            tier_floor = threshold
            tier_ceiling = RANK_TIERS[i + 1][0] if i + 1 < len(RANK_TIERS) else threshold + 500
        else:
            break
    if tier_name == "Legend":
        return tier_name
    span = max(tier_ceiling - tier_floor, 1)
    position = min(max(elo - tier_floor, 0), span - 1)
    sub_index = min(int(position / span * len(_SUB_TIER_NUMERALS)), len(_SUB_TIER_NUMERALS) - 1)
    return f"{tier_name} {_SUB_TIER_NUMERALS[sub_index]}"



# --- Level tiers (FACEIT-style 1-10, capped) ---
LEVEL_THRESHOLDS = [0, 800, 1000, 1200, 1400, 1600, 1800, 2000, 2300, 2600]


def elo_to_level(elo: int) -> int:
    """FACEIT-style level 1-10, capped at the top (unlike a naive elo //
    N division, which would grow unbounded past the highest tier)."""
    level = 1
    for i, threshold in enumerate(LEVEL_THRESHOLDS):
        if elo >= threshold:
            level = i + 1
    return level
