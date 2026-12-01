from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import auth_rate_limiter
from app.schemas.auth import LoginRequest, LogoutRequest, MeResponse, RefreshRequest, TokenResponse
from app.services.auth import authenticate, issue_tokens, revoke_refresh_token, rotate_refresh_token

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_key(request: Request) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{host}:{request.url.path}"


def _limit(request: Request) -> None:
    if not settings.rate_limit_enabled:
        return
    auth_rate_limiter.check(_client_key(request), settings.rate_limit_auth_per_minute)


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/api/v1/auth",
        max_age=settings.refresh_token_days * 24 * 60 * 60,
    )


def _presented_refresh(request: Request, body_token: str | None) -> str:
    cookie = request.cookies.get(settings.cookie_name)
    token = body_token or cookie
    if not token:
        raise AppError("INVALID_REFRESH", "Sign in again.", 401)
    return token


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _limit(request)
    user = authenticate(db, payload.email, payload.password)
    tokens = issue_tokens(db, user)
    _set_refresh_cookie(response, tokens.refresh_token)
    return tokens


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _limit(request)
    raw = _presented_refresh(request, payload.refresh_token if payload else None)
    tokens = rotate_refresh_token(db, raw)
    _set_refresh_cookie(response, tokens.refresh_token)
    return tokens


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    db: Session = Depends(get_db),
) -> Response:
    raw = None
    if payload and payload.refresh_token:
        raw = payload.refresh_token
    else:
        raw = request.cookies.get(settings.cookie_name)
    if raw:
        revoke_refresh_token(db, raw)
    response.delete_cookie(settings.cookie_name, path="/api/v1/auth")
    response.status_code = 204
    return response


@router.get("/me", response_model=MeResponse)
def me(current: MeResponse = Depends(get_current_user)) -> MeResponse:
    return current
