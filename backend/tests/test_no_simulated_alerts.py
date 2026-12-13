"""Regression tests ensuring fake/simulated conjunction alerts are not seeded or exposed."""
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.dependencies import get_current_user
from app.main import app
from app.schemas.auth import UserProfile
from app.services.alert_service import AlertService

client = TestClient(app)


@pytest.fixture(autouse=True)
def cleanup_overrides():
    yield
    app.dependency_overrides.clear()


def _operator():
    return UserProfile(
        id="u1",
        employee_id="EMP-0001",
        full_name="Test Operator",
        role="operator",
        is_active=True,
    )


@pytest.mark.asyncio
async def test_get_all_alerts_returns_empty_without_seeding_fake_data():
    mock_session = AsyncMock()
    service = AlertService(mock_session)
    service.repository = AsyncMock()
    service.repository.get_all_conjunction_alerts.return_value = []
    service.repository.get_all_alerts.return_value = []

    alerts = await service.get_all_alerts()

    assert alerts == []
    mock_session.add.assert_not_called()
    mock_session.commit.assert_not_called()


def test_simulated_and_mock_seed_endpoints_are_removed():
    app.dependency_overrides[get_current_user] = _operator
    app.dependency_overrides[get_db] = lambda: AsyncMock()

    for path in (
        "/api/v1/alerts/seed",
        "/api/v1/alerts/seed-synthetic",
        "/api/v1/alerts/seed-simulated",
        "/api/v1/alerts/reset-simulated",
        "/api/v1/alerts/undo-simulated",
    ):
        resp = client.post(path)
        assert resp.status_code in (404, 405), f"{path} unexpectedly returned {resp.status_code}"


def test_dashboard_does_not_seed_simulated_alerts_when_empty():
    app.dependency_overrides[get_current_user] = _operator
    mock_db = AsyncMock()

    scalars = [
        MagicMock(**{"scalar.return_value": 10}),   # Satellite count
        MagicMock(**{"scalar.return_value": 0}),    # ConjunctionAlert count == 0
        MagicMock(**{"scalar.return_value": 0}),    # Legacy Alert active count
        MagicMock(**{"scalar.return_value": 0}),    # Legacy Alert high risk count
        MagicMock(**{"scalar_one_or_none.return_value": None}),  # Legacy next alert
        MagicMock(**{"scalar.return_value": 550.0}),  # Avg altitude
    ]
    mock_db.execute.side_effect = scalars
    app.dependency_overrides[get_db] = lambda: mock_db

    resp = client.get("/api/v1/dashboard")
    assert resp.status_code == 200
    body = resp.json()
    assert body["active_alerts"] == 0
    assert body["high_risk_alerts"] == 0
    assert body["next_conjunction"] is None
    mock_db.add.assert_not_called()
    mock_db.commit.assert_not_called()
