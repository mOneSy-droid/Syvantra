"""
Synthetic population generator (spec §12.4: "Ma'lumot kerak ... bu 12-15
qadam atrofida qo'shiladigan modul, MVP'ning bir qismi emas"). No real
match history exists yet, so the Isolation Forest is fit against a
plausible normal-distribution population per the doc's feature list, with
a small fraction of injected outliers standing in for "obvious cheater"
behavior. Kept in its own module, separate from serving code (model.py),
so swapping this for a real query over PlayerBehaviorVector history later
doesn't touch anything else.
"""
import numpy as np

FEATURE_NAMES = ["headshot_pct", "kast", "reaction_time_ms", "spray_consistency", "aim_angle_delta"]


def generate_synthetic_population(n: int = 500, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)

    headshot_pct = rng.normal(40, 8, n).clip(0, 100)
    kast = rng.normal(70, 10, n).clip(0, 100)
    reaction_time_ms = rng.normal(220, 30, n).clip(80, 600)
    spray_consistency = rng.normal(75, 12, n).clip(0, 100)
    aim_angle_delta = rng.normal(20, 6, n).clip(0, 90)

    # A handful of injected outliers (~2%) simulating obvious cheat
    # signatures: superhuman headshot rate, inhuman reaction time, unnaturally
    # tight spray control, near-instant aim snaps.
    n_outliers = max(1, n // 50)
    outlier_idx = rng.choice(n, n_outliers, replace=False)
    headshot_pct[outlier_idx] = rng.uniform(75, 98, n_outliers)
    reaction_time_ms[outlier_idx] = rng.uniform(80, 120, n_outliers)
    spray_consistency[outlier_idx] = rng.uniform(90, 100, n_outliers)
    aim_angle_delta[outlier_idx] = rng.uniform(60, 90, n_outliers)

    return np.column_stack(
        [headshot_pct, kast, reaction_time_ms, spray_consistency, aim_angle_delta]
    )
