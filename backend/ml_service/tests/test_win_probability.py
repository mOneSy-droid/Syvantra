import time

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_predict_returns_probability_between_0_and_1():
    response = client.post("/win-probability/predict", json={"elo_diff": 0, "players_alive_a": 5, "players_alive_b": 5})
    assert response.status_code == 200
    prob = response.json()["team_a_probability"]
    assert 0.0 <= prob <= 1.0


def test_even_match_is_close_to_fifty_percent():
    response = client.post("/win-probability/predict", json={"elo_diff": 0, "players_alive_a": 5, "players_alive_b": 5})
    prob = response.json()["team_a_probability"]
    assert abs(prob - 0.5) < 0.05


def test_higher_elo_increases_probability():
    low = client.post("/win-probability/predict", json={"elo_diff": -400, "players_alive_a": 5, "players_alive_b": 5}).json()
    high = client.post("/win-probability/predict", json={"elo_diff": 400, "players_alive_a": 5, "players_alive_b": 5}).json()
    assert high["team_a_probability"] > low["team_a_probability"]


def test_player_count_advantage_increases_probability():
    even = client.post("/win-probability/predict", json={"elo_diff": 0, "players_alive_a": 5, "players_alive_b": 5}).json()
    advantage = client.post("/win-probability/predict", json={"elo_diff": 0, "players_alive_a": 5, "players_alive_b": 2}).json()
    assert advantage["team_a_probability"] > even["team_a_probability"]


def test_inference_latency_under_50ms():
    payload = {"elo_diff": 150, "players_alive_a": 4, "players_alive_b": 5}
    start = time.perf_counter()
    for _ in range(20):
        client.post("/win-probability/predict", json=payload)
    elapsed_ms_per_call = (time.perf_counter() - start) * 1000 / 20
    assert elapsed_ms_per_call < 50, f"{elapsed_ms_per_call}ms per call exceeds the 50ms budget (spec §13.4)"
