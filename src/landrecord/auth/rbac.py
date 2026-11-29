"""Role-based access control. Roles map to permissions; routes declare the permission they need."""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from landrecord.core.db import get_db
from landrecord.core.models import User
from landrecord.core.security import decode_access_token

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "admin": frozenset({
        "users:manage", "documents:write", "records:read", "records:write",
        "records:decide", "audit:read", "dashboard:read", "export:run",
    }),
    "operator": frozenset({
        "documents:write", "records:read", "records:write", "dashboard:read", "export:run",
    }),
    "reviewer": frozenset({
        "records:read", "records:write", "records:decide", "audit:read", "dashboard:read",
    }),
    "viewer": frozenset({"records:read", "dashboard:read"}),
}

ROLES = tuple(ROLE_PERMISSIONS)
_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sign in to continue.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None:
        raise unauthorized
    user_id = decode_access_token(creds.credentials)
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise unauthorized
    return user


def require(permission: str):
    def dependency(user: User = Depends(current_user)) -> User:
        if permission not in ROLE_PERMISSIONS.get(user.role, frozenset()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your role ({user.role}) cannot perform this action.",
            )
        return user

    return dependency
