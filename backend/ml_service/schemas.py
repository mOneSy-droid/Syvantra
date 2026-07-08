from pydantic import BaseModel, Field


class WinProbabilityRequest(BaseModel):
    elo_diff: float = Field(..., description="Team A average ELO minus Team B average ELO.")
    players_alive_a: int = Field(5, ge=0, le=5)
    players_alive_b: int = Field(5, ge=0, le=5)
    economy_diff: float = Field(0.0, description="Team A economy value minus Team B's, in in-game currency.")
    round_number: int = Field(1, ge=1)


class WinProbabilityResponse(BaseModel):
    team_a_probability: float


class AnticheatScoreRequest(BaseModel):
    """PlayerBehaviorVector (spec §12.2) — one match's worth of aggregated
    behavioral features for a single player."""

    headshot_pct: float = Field(..., ge=0, le=100)
    kast: float = Field(..., ge=0, le=100, description="Kill/Assist/Survive/Trade %.")
    reaction_time_ms: float = Field(..., ge=0)
    spray_consistency: float = Field(..., ge=0, le=100)
    aim_angle_delta: float = Field(..., ge=0, le=180, description="Average snap angle, degrees.")


class AnticheatScoreResponse(BaseModel):
    """Deliberately has NO action/ban/verdict field (spec §12.4/§11.2:
    false positives are expensive — this service only ever produces a
    signal for a human/review_queue, never an automatic punishment)."""

    suspicion_score: float = Field(..., ge=0, le=100)
    contributing_factors: list[str]
