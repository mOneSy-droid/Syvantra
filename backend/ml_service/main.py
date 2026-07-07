from fastapi import FastAPI

from anticheat.model import score_player
from schemas import (
    AnticheatScoreRequest,
    AnticheatScoreResponse,
    WinProbabilityRequest,
    WinProbabilityResponse,
)
from win_probability.model import predict_win_probability

app = FastAPI(
    title="Syvantra ML Service",
    description=(
        "Win-probability inference and ML-based anti-cheat anomaly scoring "
        "(spec §12/§13). Deliberately separate from the Django monolith — "
        "see §12.5: 'Model serving: FastAPI mikroservis'."
    ),
    version="1.0.0",
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/win-probability/predict", response_model=WinProbabilityResponse)
def win_probability_predict(payload: WinProbabilityRequest) -> WinProbabilityResponse:
    probability = predict_win_probability(
        elo_diff=payload.elo_diff,
        players_alive_a=payload.players_alive_a,
        players_alive_b=payload.players_alive_b,
        economy_diff=payload.economy_diff,
    )
    return WinProbabilityResponse(team_a_probability=probability)


@app.post("/anticheat/score", response_model=AnticheatScoreResponse)
def anticheat_score(payload: AnticheatScoreRequest) -> AnticheatScoreResponse:
    suspicion_score, contributing_factors = score_player(
        headshot_pct=payload.headshot_pct,
        kast=payload.kast,
        reaction_time_ms=payload.reaction_time_ms,
        spray_consistency=payload.spray_consistency,
        aim_angle_delta=payload.aim_angle_delta,
    )
    return AnticheatScoreResponse(suspicion_score=suspicion_score, contributing_factors=contributing_factors)
