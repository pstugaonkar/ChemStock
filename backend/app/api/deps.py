import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.services.auth import load_me
from app.schemas.auth import MeResponse

_bearer = HTTPBearer(auto_error=False)


def require_any_permission(*codes: str):
    def checker(current: MeResponse = Depends(get_current_user)) -> MeResponse:
        if current.organization is None or not any(code in current.permissions for code in codes):
            raise AppError("FORBIDDEN", "You do not have access to this action.", 403)
        return current

    return checker


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> MeResponse:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError("UNAUTHENTICATED", "Sign in again.", 401)
    try:
        user_id: uuid.UUID = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise AppError("UNAUTHENTICATED", "Sign in again.", 401) from exc
    return load_me(db, user_id)
