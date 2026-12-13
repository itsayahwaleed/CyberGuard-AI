"""
PHASE 10 tests: /api/simulation/* - real batch processing of a
synthetic (non-real) dataset through the real prediction pipeline.

SimulationService keeps process-wide class state (documented design
choice - see backend/services/simulation_service.py), so every test
resets it explicitly to avoid cross-test pollution.
"""

import pytest

from backend.services.simulation_service import SimulationService


def _login(client, make_user, email="simuser@cyberguard.local"):
    make_user(email=email, role="analyst")
    resp = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return resp.get_json()["data"]["access_token"]


@pytest.fixture(autouse=True)
def _reset_simulation_state():
    SimulationService._reset_internal_state_for_testing()
    yield
    SimulationService._reset_internal_state_for_testing()


def test_status_before_start(client, make_user):
    token = _login(client, make_user)
    response = client.get("/api/simulation/status", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"] == {"status": "stopped", "processed": 0, "total": 0}


def test_start_without_model_returns_503(client, make_user, monkeypatch, no_model_service):
    import backend.services.prediction_service as prediction_service_module

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", no_model_service)

    token = _login(client, make_user)
    response = client.post("/api/simulation/start", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 503
    assert body["success"] is False


def test_start_with_synthetic_dataset_processes_a_real_batch(
    client, make_user, monkeypatch, test_prediction_service, synthetic_raw_dir
):
    import backend.services.prediction_service as prediction_service_module

    monkeypatch.setattr(prediction_service_module, "default_prediction_service", test_prediction_service)

    import ml.data.loader as loader_module

    monkeypatch.setattr(loader_module, "RAW_DATA_DIR", synthetic_raw_dir)

    token = _login(client, make_user)
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post("/api/simulation/start", headers=headers)
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"]["status"] in ("running", "stopped")
    assert body["data"]["processed"] > 0

    from backend.models import Detection

    assert Detection.query.count() == body["data"]["processed"]


def test_pause_when_not_running_returns_400(client, make_user):
    token = _login(client, make_user)
    response = client.post("/api/simulation/pause", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 400


def test_reset_clears_progress(client, make_user):
    SimulationService._processed = 5
    SimulationService._total = 10
    SimulationService._status = "paused"

    token = _login(client, make_user)
    response = client.post("/api/simulation/reset", headers={"Authorization": f"Bearer {token}"})
    body = response.get_json()

    assert response.status_code == 200
    assert body["data"] == {"status": "stopped", "processed": 0, "total": 0}
