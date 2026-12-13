"""Regression tests for bug #7: blocking Supabase/JWKS calls ran on the asyncio event loop."""
import threading
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi.security import HTTPAuthorizationCredentials

from app.dependencies import get_current_user


class _FakeAdmin:
    def __init__(self, seen):
        self.seen = seen

    def table(self, *_): return self
    def select(self, *_): return self
    def eq(self, *_): return self
    def maybe_single(self): return self

    def execute(self):
        self.seen["db"] = threading.get_ident()
        return SimpleNamespace(data={
            "id": "u1", "employee_id": "EMP-0001", "full_name": "Test User",
            "role": "operator", "department": None, "is_active": True, "last_login_at": None,
        })


@pytest.mark.asyncio
async def test_get_current_user_runs_blocking_calls_off_the_event_loop():
    loop_thread = threading.get_ident()
    seen = {}

    def fake_decode(token):
        seen["decode"] = threading.get_ident()
        return {"sub": "u1"}

    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="tok")
    with patch("app.dependencies.decode_access_token", fake_decode), \
         patch("app.dependencies.get_admin_client", return_value=_FakeAdmin(seen)):
        user = await get_current_user(creds)

    assert user.employee_id == "EMP-0001"
    assert seen["decode"] != loop_thread, "JWT/JWKS work must not run on the event loop"
    assert seen["db"] != loop_thread, "Supabase profile lookup must not run on the event loop"
