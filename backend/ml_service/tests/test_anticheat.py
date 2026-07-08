from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

NORMAL_PLAYER = {
    "headshot_pct": 40.0,
    "kast": 70.0,
    "reaction_time_ms": 220.0,
    "spray_consistency": 75.0,
    "aim_angle_delta": 20.0,
}

SUSPICIOUS_PLAYER = {
    "headshot_pct": 92.0,
    "kast": 90.0,
    "reaction_time_ms": 90.0,
    "spray_consistency": 98.0,
    "aim_angle_delta": 85.0,
}


def test_suspicion_score_in_valid_range():
    response = client.post("/anticheat/score", json=NORMAL_PLAYER)
    assert response.status_code == 200
    body = response.json()
    assert 0.0 <= body["suspicion_score"] <= 100.0


def test_response_never_contains_a_ban_or_action_field():
    response = client.post("/anticheat/score", json=SUSPICIOUS_PLAYER).json()
    assert "action" not in response
    assert "ban" not in response
    assert "verdict" not in response
    assert set(response.keys()) == {"suspicion_score", "contributing_factors"}


def test_obviously_suspicious_player_scores_higher_than_normal_player():
    normal = client.post("/anticheat/score", json=NORMAL_PLAYER).json()
    suspicious = client.post("/anticheat/score", json=SUSPICIOUS_PLAYER).json()
    assert suspicious["suspicion_score"] > normal["suspicion_score"]


def test_suspicious_player_has_contributing_factors_listed():
    suspicious = client.post("/anticheat/score", json=SUSPICIOUS_PLAYER).json()
    assert len(suspicious["contributing_factors"]) > 0
    assert "headshot_pct_anomaly" in suspicious["contributing_factors"]
