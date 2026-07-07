"""
Trust Score tier tables (spec doc §6 / §Bosqich 6). Kept here, shared by
apps.accounts (User.trust_label / User.queue_tier) and apps.trust (report
escalation, AFK ladder) so the two apps never disagree about the thresholds.
"""

# (floor, frontend label) — matches src/types.ts UserStats.trustScore enum
TRUST_LABEL_TIERS = [
    (80, "Excellent"),
    (50, "Good"),
    (20, "Medium"),
    (0, "Low"),
]

# (floor, internal queue-routing tier) — matches spec doc's Trusted/Normal/
# Restricted queue/Shadow queue/Ban ladder
QUEUE_TIERS = [
    (80, "trusted"),
    (50, "normal"),
    (20, "restricted"),
    (1, "shadow"),
    (0, "banned"),
]


def trust_score_to_label(score: int) -> str:
    for floor, label in TRUST_LABEL_TIERS:
        if score >= floor:
            return label
    return "Low"


def trust_score_to_queue_tier(score: int) -> str:
    for floor, tier in QUEUE_TIERS:
        if score >= floor:
            return tier
    return "banned"
