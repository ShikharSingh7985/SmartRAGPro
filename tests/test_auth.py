from datetime import timedelta
from unittest.mock import Mock

import jwt
import pytest
from sqlalchemy import select

from backend.app.core.config import get_settings
from backend.app.models.entities import User, now
from tests.conftest import authenticate


def test_registration_login_logout(stack):
    client, factory, _ = stack
    headers = authenticate(client, "Alice@example.com")
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"
    with factory() as db:
        user = db.scalar(select(User))
        assert user.password_hash.startswith("$argon2id$")
        assert "strong-test-password" not in user.password_hash
    assert (
        client.post(
            "/api/v1/auth/register",
            json={"email": "alice@example.com", "password": "strong-test-password"},
        ).status_code
        == 201
    )
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_browser_session_survives_refresh_and_is_revoked(stack):
    import re

    from backend.app.api.v1.browser_auth import COOKIE, session_key

    client, _, resources = stack
    authenticate(client)
    if isinstance(resources.redis, Mock):
        records = {}
        resources.redis.setex.side_effect = lambda key, ttl, value: records.update({key: value})
        resources.redis.get.side_effect = records.get
    page = client.get("/api/v1/auth/browser/login")
    assert page.status_code == 200
    assert page.headers["referrer-policy"] == "same-origin"
    assert "form-action 'self' http://localhost:8501" in page.headers["content-security-policy"]
    csrf = re.search(r'name="csrf" value="([^"]+)"', page.text)[1]
    form = {"email": "alice@example.com", "password": "strong-test-password", "csrf": csrf}
    assert (
        client.post(
            "/api/v1/auth/browser/login", data=form, headers={"Origin": "https://evil.example"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/browser/login",
            data={**form, "csrf": "wrong"},
            headers={"Origin": "http://localhost:8000"},
        ).status_code
        == 403
    )
    response = client.post(
        "/api/v1/auth/browser/login",
        data=form,
        headers={"Origin": "http://localhost:8000"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "http://localhost:8501/"
    handle = response.cookies[COOKIE]
    cookie_header = response.headers.get_list("set-cookie")[0]
    assert "HttpOnly" in cookie_header and "SameSite=lax" in cookie_header
    assert handle not in str(resources.redis.get(session_key(handle, get_settings())))
    for _ in range(2):
        resumed = client.post("/api/v1/auth/browser/resume", json={"session": handle})
        assert resumed.status_code == 200
        headers = {"Authorization": "Bearer " + resumed.json()["access_token"]}
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.post("/api/v1/auth/browser/resume", json={"session": handle}).status_code == 401
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_wrong_credentials_and_validation(stack):
    client, _, _ = stack
    authenticate(client)
    for email in ["alice@example.com", "unknown@example.com"]:
        assert (
            client.post(
                "/api/v1/auth/login", json={"email": email, "password": "wrong-password-value"}
            ).status_code
            == 401
        )
    assert (
        client.post("/api/v1/auth/register", json={"email": "bad", "password": "short"}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                "email": "bob@example.com",
                "password": "strong-test-password",
                "user_id": "injected",
            },
        ).status_code
        == 422
    )


@pytest.mark.parametrize("path", ["/auth/me", "/documents", "/conversations"])
def test_unauthorized(stack, path):
    client, _, _ = stack
    assert client.get("/api/v1" + path).status_code == 401
    assert (
        client.get("/api/v1" + path, headers={"Authorization": "Bearer invalid"}).status_code == 401
    )


@pytest.mark.parametrize(
    "change",
    [
        "expired",
        "issuer",
        "audience",
        "algorithm",
        "signature",
        "missing",
        "purpose",
        "version",
        "jti",
    ],
)
def test_jwt_validation(stack, change):
    client, _, _ = stack
    headers = authenticate(client)
    settings = get_settings()
    secret = settings.jwt_secret.get_secret_value()
    token = headers["Authorization"].split()[1]
    claims = jwt.decode(token, secret, algorithms=["HS256"], audience=settings.jwt_audience)
    if change == "expired":
        claims["exp"] = now() - timedelta(seconds=1)
    elif change == "issuer":
        claims["iss"] = "attacker"
    elif change == "audience":
        claims["aud"] = "attacker"
    elif change == "missing":
        del claims["exp"]
    elif change == "purpose":
        claims["type"] = "refresh"
    elif change == "version":
        claims["ver"] = False
    elif change == "jti":
        claims["jti"] = "not-a-uuid"
    token = jwt.encode(
        claims,
        "wrong-secret-at-least-32-characters" if change == "signature" else secret,
        algorithm="HS384" if change == "algorithm" else "HS256",
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code
        == 401
    )
