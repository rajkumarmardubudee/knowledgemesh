import asyncio
import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient

from knowledgemesh.auth.application.rbac import RoleManager
from knowledgemesh.auth.application.token_validator import TokenValidator
from knowledgemesh.auth.domain.models import Permission
from knowledgemesh.auth.infrastructure.oidc import OidcMetadataClient
from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError
from knowledgemesh.main import create_app


def test_hs256_token_validation_maps_user_roles_and_permissions() -> None:
    asyncio.run(_test_hs256_token_validation_maps_user_roles_and_permissions())


async def _test_hs256_token_validation_maps_user_roles_and_permissions() -> None:
    settings = Settings(
        auth_enabled=True,
        auth_hs256_secret="secret",
        auth_issuer="https://idp.example.test",
        auth_audience="knowledgemesh",
    )
    role_manager = RoleManager()
    validator = TokenValidator(
        settings=settings,
        role_manager=role_manager,
        oidc_client=OidcMetadataClient(settings=settings),
    )
    token = _jwt(
        secret="secret",
        claims={
            "sub": "user-1",
            "email": "user@example.test",
            "roles": ["analyst"],
            "scope": "openid profile knowledge:read",
            "iss": "https://idp.example.test",
            "aud": "knowledgemesh",
            "exp": _timestamp(minutes=10),
        },
    )

    result = await validator.validate(token)

    assert result.user.subject == "user-1"
    assert result.user.email == "user@example.test"
    assert "analyst" in result.user.roles
    assert Permission.RUN_CHAT in result.user.permissions
    assert result.user.provider == "oidc"


def test_hs256_token_validation_rejects_expired_token() -> None:
    asyncio.run(_test_hs256_token_validation_rejects_expired_token())


async def _test_hs256_token_validation_rejects_expired_token() -> None:
    settings = Settings(auth_hs256_secret="secret")
    validator = TokenValidator(
        settings=settings,
        role_manager=RoleManager(),
        oidc_client=OidcMetadataClient(settings=settings),
    )
    token = _jwt(secret="secret", claims={"sub": "user-1", "exp": _timestamp(minutes=-1)})

    try:
        await validator.validate(token)
    except ApiError as exc:
        assert exc.code == "invalid_token"
        assert exc.status_code == 401
    else:
        raise AssertionError("Expired token should fail validation")


def test_role_manager_denies_missing_permission() -> None:
    settings = Settings(auth_hs256_secret="secret")
    role_manager = RoleManager()
    validator = TokenValidator(
        settings=settings,
        role_manager=role_manager,
        oidc_client=OidcMetadataClient(settings=settings),
    )
    token = _jwt(secret="secret", claims={"sub": "user-1", "roles": ["reader"]})
    result = asyncio.run(validator.validate(token))

    try:
        role_manager.require_permissions(result.user, {Permission.MANAGE_USERS})
    except ApiError as exc:
        assert exc.code == "permission_denied"
        assert exc.status_code == 403
    else:
        raise AssertionError("Missing permission should be denied")


def test_auth_middleware_enforces_bearer_token_when_enabled() -> None:
    settings = Settings(auth_enabled=True, auth_hs256_secret="secret")
    client = TestClient(create_app(settings))

    missing = client.get("/api/v1/auth/me")
    assert missing.status_code == 401

    token = _jwt(secret="secret", claims={"sub": "admin-1", "roles": ["admin"]})
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["subject"] == "admin-1"
    assert "admin" in response.json()["roles"]


def _jwt(*, secret: str, claims: dict[str, Any]) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    encoded_header = _b64(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    encoded_claims = _b64(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{encoded_header}.{encoded_claims}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{encoded_header}.{encoded_claims}.{_b64(signature)}"


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _timestamp(*, minutes: int) -> int:
    return int((datetime.now(tz=UTC) + timedelta(minutes=minutes)).timestamp())
