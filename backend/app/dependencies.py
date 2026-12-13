"""
FastAPI dependencies for authentication and role-based authorization.

get_current_user:
    Validates the bearer token, then loads the caller's profile
    (employee_id, role, active flag, ...) from public.profiles using
    the admin (service-role) client so this works regardless of RLS.

require_role(*roles):
    A dependency factory used on route declarations, e.g.:
        Depends(require_role("admin"))
        Depends(require_role("admin", "operator"))
"""
from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import TokenError, decode_access_token
from app.core.supabase_client import get_admin_client
from app.schemas.auth import UserProfile

bearer_scheme = HTTPBearer(auto_error=True)

PROFILE_COLUMNS = "id, employee_id, full_name, role, department, is_active, last_login_at"


def _load_profile(user_id: str):
    """Blocking Supabase lookup. Always run via run_in_threadpool, never directly on the event loop."""
    admin = get_admin_client()
    return (
        admin.table("profiles")
        .select(PROFILE_COLUMNS)
        .eq("id", user_id)
        .maybe_single()
        .execute()
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> UserProfile:
    token = credentials.credentials

    try:
        # decode_access_token may fetch the JWKS over the network (blocking), so keep it off the event loop.
        payload = await run_in_threadpool(decode_access_token, token)
    except TokenError as e:
        import logging
        logging.getLogger(__name__).error(f"JWT Validation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload.")

    result = await run_in_threadpool(_load_profile, user_id)

    if not result or not result.data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User profile not found.")

    profile = result.data
    if not profile.get("is_active", False):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Account is deactivated.")

    return UserProfile(**profile)


def require_role(*allowed_roles: str):
    async def _checker(user: UserProfile = Depends(get_current_user)) -> UserProfile:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return user

    return _checker
