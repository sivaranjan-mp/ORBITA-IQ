"""Regression tests for bug #6: GET /satellites/debug/celestrak was unauthenticated."""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_current_user
from app.main import app
from app.schemas.auth import UserProfile

client = TestClient(app)
URL = "/api/v1/satellites/debug/celestrak"


@pytest.fixture(autouse=True)
def cleanup_overrides():
    yield
    app.dependency_overrides.clear()


def _user(role):
    return UserProfile(id="u1", employee_id="EMP-0001", full_name="Test", role=role, is_active=True)


def test_requires_authentication():
    assert client.get(URL).status_code in (401, 403)


def test_operator_is_forbidden():
    app.dependency_overrides[get_current_user] = lambda: _user("operator")
    assert client.get(URL).status_code == 403


def test_invalid_norad_id_is_rejected():
    app.dependency_overrides[get_current_user] = lambda: _user("admin")
    assert client.get(URL, params={"norad_id": 0}).status_code == 422


def test_admin_gets_trimmed_diagnostics_without_full_header_dump():
    app.dependency_overrides[get_current_user] = lambda: _user("admin")

    class FakeResponse:
        status_code = 200
        headers = {"content-type": "text/plain", "set-cookie": "secret", "x-internal": "1"}
        text = "ISS (ZARYA)\n1 25544U ...\n2 25544 ..."

    class FakeClient:
        def __init__(self, *a, **k): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def get(self, url, timeout=None): return FakeResponse()

    with patch("app.api.v1.endpoints.satellites.httpx.AsyncClient", FakeClient):
        resp = client.get(URL, params={"norad_id": 25544})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status_code"] == 200
    assert "headers" not in body and "secret" not in resp.text
