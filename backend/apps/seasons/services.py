from .models import Season, UserSeasonProgress

MATCH_XP = 50
WIN_BONUS_XP = 30


def get_active_season() -> Season | None:
    return Season.objects.filter(is_active=True).first()


def award_match_xp(user, season: Season, won: bool) -> UserSeasonProgress:
    """Called from apps.elo.tasks.apply_match_result for every participant
    once an active season exists — flat XP per match, bonus for a win."""
    progress, _ = UserSeasonProgress.objects.get_or_create(season=season, user=user)
    progress.xp += MATCH_XP + (WIN_BONUS_XP if won else 0)
    progress.save(update_fields=["xp"])
    return progress


def grant_premium_pass(user) -> UserSeasonProgress | None:
    """Called from apps.payments.services.mark_transaction_succeeded for a
    purpose="battle_pass" Transaction. Returns None (no-op) if there's no
    active season to grant a pass for."""
    season = get_active_season()
    if season is None:
        return None
    progress, _ = UserSeasonProgress.objects.get_or_create(season=season, user=user)
    progress.has_premium_pass = True
    progress.save(update_fields=["has_premium_pass"])
    return progress
