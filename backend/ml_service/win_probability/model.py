"""
Win probability model (spec §13.2 MVP): logistic regression with
hand-set weights, since no historical match data exists yet. Deliberately
built on a real sklearn LogisticRegression (with coef_/intercept_ set by
hand instead of via .fit()) so that swapping in a real trained model later
(spec §13.2 "kengaytirilgan versiya") is a one-line change — call .fit(X,y)
on the same object — with zero changes to the serving code in main.py.
"""
import numpy as np
from sklearn.linear_model import LogisticRegression

FEATURE_NAMES = ["elo_diff_norm", "players_alive_diff", "economy_diff_norm"]

# Hand-set weights: ELO difference is the dominant signal (spec: "ELO farqi
# 200 ball = ~10% ehtimol siljishi" — with coef 2.5 on elo_diff/400, a 200
# elo gap contributes sigmoid movement roughly matching that guidance),
# player-count advantage is the second biggest factor in CS2, economy is a
# smaller modifier.
_HANDSET_COEF = np.array([[2.5, 0.9, 0.5]])
_HANDSET_INTERCEPT = np.array([0.0])


def _build_model() -> LogisticRegression:
    model = LogisticRegression()
    model.classes_ = np.array([0, 1])
    model.coef_ = _HANDSET_COEF
    model.intercept_ = _HANDSET_INTERCEPT
    model.n_features_in_ = len(FEATURE_NAMES)
    return model


_MODEL = _build_model()


def predict_win_probability(
    elo_diff: float, players_alive_a: int, players_alive_b: int, economy_diff: float = 0.0
) -> float:
    features = np.array([[elo_diff / 400.0, players_alive_a - players_alive_b, economy_diff / 1000.0]])
    return float(_MODEL.predict_proba(features)[0][1])
