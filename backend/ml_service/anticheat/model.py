"""
Anti-cheat anomaly detection (spec §12 — the ML layer on top of the
rule-based trust score system). Isolation Forest, trained on the synthetic
population (synthetic_data.py) since real labeled cheat data doesn't exist
yet (§12.4). Serving code here is intentionally decoupled from both the
training data source and the model type, so upgrading to a real dataset or
a supervised XGBoost classifier later (§12.3 "o'rta bosqich") only means
replacing _train_model()'s body — main.py never changes.
"""
import numpy as np
from sklearn.ensemble import IsolationForest

from .synthetic_data import FEATURE_NAMES, generate_synthetic_population

# Anomalous-direction thresholds used purely to label *which* factors are
# suspicious in the response (not the score itself — that comes from the
# Isolation Forest's decision function).
_FACTOR_THRESHOLDS = {
    "headshot_pct": (">", 65),
    "reaction_time_ms": ("<", 150),
    "spray_consistency": (">", 88),
    "aim_angle_delta": (">", 50),
}


def _train_model() -> IsolationForest:
    population = generate_synthetic_population()
    model = IsolationForest(n_estimators=200, contamination=0.05, random_state=42)
    model.fit(population)
    return model


_MODEL = _train_model()


def score_player(
    headshot_pct: float, kast: float, reaction_time_ms: float, spray_consistency: float, aim_angle_delta: float
) -> tuple[float, list[str]]:
    features = np.array([[headshot_pct, kast, reaction_time_ms, spray_consistency, aim_angle_delta]])

    # decision_function: higher = more normal, lower/negative = more anomalous.
    raw = float(_MODEL.decision_function(features)[0])
    suspicion_score = float(np.clip((0.5 - raw) * 100, 0, 100))

    values = {
        "headshot_pct": headshot_pct,
        "reaction_time_ms": reaction_time_ms,
        "spray_consistency": spray_consistency,
        "aim_angle_delta": aim_angle_delta,
    }
    contributing_factors = []
    for name, (direction, threshold) in _FACTOR_THRESHOLDS.items():
        value = values[name]
        if (direction == ">" and value > threshold) or (direction == "<" and value < threshold):
            contributing_factors.append(f"{name}_anomaly")

    return suspicion_score, contributing_factors


__all__ = ["score_player", "FEATURE_NAMES"]
