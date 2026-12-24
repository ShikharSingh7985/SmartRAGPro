"""Browser login bridge. The cookie contains an opaque, expiring session handle."""

import hashlib
import hmac
import json
import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field, SecretStr, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.api.v1.routes import authenticate_credentials
from backend.app.core.config import Settings, get_settings
from backend.app.core.security import issue_token
from backend.app.db.session import get_db
from backend.app.models.entities import User
from backend.app.schemas.api import Credentials
from backend.app.services.resources import Resources, get_resources

router = APIRouter(prefix="/api/v1/auth/browser", tags=["auth"])
COOKIE = "smartrag_browser_session"
CSRF_COOKIE = "smartrag_login_csrf"
LOGIN_PATH = "/api/v1/auth/browser/login"


class BrowserResume(BaseModel):
    session: SecretStr = Field(min_length=64, max_length=64)


class BrowserAccess(BaseModel):
    access_token: str
    expires_in: int


def session_key(handle: str, settings: Settings) -> str:
    digest = hmac.new(
        settings.jwt_secret.get_secret_value().encode(), handle.encode(), hashlib.sha256
    )
    return "browser-session:" + digest.hexdigest()


def login_page(settings: Settings, *, failed: bool = False) -> HTMLResponse:
    csrf = secrets.token_urlsafe(32)
    error = '<p role="alert">Incorrect email or password.</p>' if failed else ""
    response = HTMLResponse(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Sign in · SmartRAG Pro</title></head><body><main>"
        "<h1>SmartRAG Pro</h1><p>Sign in to your private document workspace.</p>"
        + error
        + f'<form method="post" action="{LOGIN_PATH}">'
        + f'<input type="hidden" name="csrf" value="{csrf}">'
        + '<p><label>Email <input name="email" type="email" autocomplete="username" '
        'maxlength="254" required></label></p>'
        '<p><label>Password <input name="password" type="password" '
        'autocomplete="current-password" maxlength="128" required></label></p>'
        '<button type="submit">Sign in</button></form></main></body></html>',
        status_code=401 if failed else 200,
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf,
        max_age=600,
        path=LOGIN_PATH,
        httponly=True,
        secure=settings.browser_login_origin.startswith("https://"),
        samesite="strict",
    )
    return response


@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
def browser_login_page(settings: Settings = Depends(get_settings)) -> HTMLResponse:
    return login_page(settings)


@router.post("/login", include_in_schema=False, response_model=None)
def browser_login(
    request: Request,
    email: str = Form(max_length=254),
    password: str = Form(max_length=128),
    csrf: str = Form(max_length=128),
    db: Session = Depends(get_db),
    resources: Resources = Depends(get_resources),
    settings: Settings = Depends(get_settings),
) -> HTMLResponse | RedirectResponse:
    if (
        request.headers.get("origin") != settings.browser_login_origin.rstrip("/")
        or not secrets.compare_digest(request.cookies.get(CSRF_COOKIE, ""), csrf)
        or not csrf
    ):
        raise HTTPException(403, "Sign-in form expired; open it again")
    try:
        user = authenticate_credentials(db, resources, Credentials(email=email, password=password))
    except ValidationError:
        return login_page(settings, failed=True)
    except HTTPException as exc:
        if exc.status_code == 401:
            return login_page(settings, failed=True)
        raise
    handle = secrets.token_urlsafe(48)
    ttl = settings.refresh_token_days * 86400
    try:
        resources.redis.setex(
            session_key(handle, settings),
            ttl,
            json.dumps({"owner": str(user.id), "version": user.token_version}),
        )
    except Exception:
        raise HTTPException(503, "Session service unavailable") from None
    db.commit()
    response = RedirectResponse(settings.browser_app_url.rstrip("/") + "/", status_code=303)
    response.set_cookie(
        COOKIE,
        handle,
        max_age=ttl,
        path="/",
        httponly=True,
        secure=settings.browser_login_origin.startswith("https://"),
        samesite="lax",
    )
    response.delete_cookie(CSRF_COOKIE, path=LOGIN_PATH)
    return response


@router.post("/resume", response_model=BrowserAccess)
def resume(
    body: BrowserResume,
    db: Session = Depends(get_db),
    resources: Resources = Depends(get_resources),
    settings: Settings = Depends(get_settings),
) -> BrowserAccess:
    handle = body.session.get_secret_value()
    if not handle.isascii():
        raise HTTPException(401, "Valid authentication required")
    try:
        value = resources.redis.get(session_key(handle, settings))
    except Exception:
        raise HTTPException(503, "Session service unavailable") from None
    if not isinstance(value, (str, bytes)):
        raise HTTPException(401, "Valid authentication required")
    try:
        session = json.loads(value)
        owner = UUID(session["owner"])
    except (ValueError, TypeError, KeyError):
        raise HTTPException(401, "Valid authentication required") from None
    user = db.scalar(select(User).where(User.id == owner).with_for_update())
    if (
        not user
        or not user.is_active
        or user.deleted_at
        or user.token_version != session.get("version")
    ):
        raise HTTPException(401, "Valid authentication required")
    return BrowserAccess(
        access_token=issue_token(user, settings), expires_in=settings.access_token_minutes * 60
    )
