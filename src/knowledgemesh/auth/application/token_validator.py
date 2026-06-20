import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime
from typing import Any

from knowledgemesh.auth.application.rbac import RoleManager
from knowledgemesh.auth.domain.models import (
    AuthProvider,
    AuthenticatedUser,
    TokenValidationResult,
    utc_from_timestamp,
)
from knowledgemesh.auth.infrastructure.oidc import OidcMetadataClient
from knowledgemesh.core.config import Settings
from knowledgemesh.core.exceptions import ApiError


class TokenValidator:
    def __init__(
        self,
        *,
        settings: Settings,
        role_manager: RoleManager,
        oidc_client: OidcMetadataClient,
    ) -> None:
        self._settings = settings
        self._role_manager = role_manager
        self._oidc_client = oidc_client

    async def validate(self, token: str) -> TokenValidationResult:
        claims = await self._decode_and_validate(token)
        self._validate_registered_claims(claims)
        user = self._claims_to_user(claims)
        user = self._role_manager.enrich_user(user)
        return TokenValidationResult(user=user, claims=claims, raw_token=token)

    async def _decode_and_validate(self, token: str) -> dict[str, Any]:
        header = self._unverified_header(token)
        algorithm = header.get("alg")
        if algorithm == "HS256":
            return self._decode_hs256(token)
        return await self._decode_with_pyjwt(token)

    def _decode_hs256(self, token: str) -> dict[str, Any]:
        if not self._settings.auth_hs256_secret:
            raise ApiError(
                code="jwt_secret_required",
                message="HS256 token validation requires KM_AUTH_HS256_SECRET.",
                status_code=500,
            )

        parts = token.split(".")
        if len(parts) != 3:
            raise self._invalid_token("JWT must have three parts.")

        signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
        expected = hmac.new(
            self._settings.auth_hs256_secret.encode("utf-8"),
            signing_input,
            hashlib.sha256,
        ).digest()
        actual = self._b64decode(parts[2])
        if not hmac.compare_digest(expected, actual):
            raise self._invalid_token("JWT signature is invalid.")

        try:
            return json.loads(self._b64decode(parts[1]))
        except json.JSONDecodeError as exc:
            raise self._invalid_token("JWT payload is not valid JSON.") from exc

    async def _decode_with_pyjwt(self, token: str) -> dict[str, Any]:
        try:
            import jwt
            from jwt import PyJWKClient
        except ImportError as exc:
            raise ApiError(
                code="pyjwt_required",
                message="Install pyjwt[crypto] to validate asymmetric OAuth2/OIDC JWTs.",
                status_code=500,
            ) from exc

        key: Any = None
        algorithms = ["RS256", "RS384", "RS512", "ES256", "ES384", "ES512"]
        jwks_url = self._settings.auth_jwks_url
        if not jwks_url and self._settings.auth_oidc_discovery_url:
            metadata = await self._oidc_client.metadata()
            jwks_url = metadata.get("jwks_uri")

        if jwks_url:
            key = PyJWKClient(jwks_url).get_signing_key_from_jwt(token).key

        try:
            return jwt.decode(
                token,
                key=key,
                algorithms=algorithms,
                audience=self._settings.auth_audience,
                issuer=self._settings.auth_issuer,
                options={"verify_aud": self._settings.auth_audience is not None},
            )
        except jwt.PyJWTError as exc:
            raise self._invalid_token(str(exc)) from exc

    def _validate_registered_claims(self, claims: dict[str, Any]) -> None:
        now = datetime.now(tz=UTC)
        expires_at = utc_from_timestamp(claims.get("exp"))
        not_before = utc_from_timestamp(claims.get("nbf"))

        if expires_at and expires_at <= now:
            raise self._invalid_token("JWT is expired.")
        if not_before and not_before > now:
            raise self._invalid_token("JWT is not valid yet.")

        issuer = claims.get("iss")
        if self._settings.auth_issuer and issuer != self._settings.auth_issuer:
            raise self._invalid_token("JWT issuer is invalid.")

        audience = self._audience(claims.get("aud"))
        if self._settings.auth_audience and self._settings.auth_audience not in audience:
            raise self._invalid_token("JWT audience is invalid.")

        scopes = self._scopes(claims)
        missing_scopes = set(self._settings.auth_required_scopes) - scopes
        if missing_scopes:
            raise ApiError(
                code="insufficient_scope",
                message="Token does not include required OAuth2 scopes.",
                status_code=403,
                details={"missing_scopes": sorted(missing_scopes)},
            )

    def _claims_to_user(self, claims: dict[str, Any]) -> AuthenticatedUser:
        subject = claims.get("sub")
        if not subject:
            raise self._invalid_token("JWT subject is missing.")

        roles = self._roles(claims)
        scopes = self._scopes(claims)
        provider = (
            AuthProvider.OIDC
            if "openid" in scopes or "idp" in claims
            else AuthProvider.OAUTH2
        )
        tenant_id = claims.get("tenant_id") or claims.get("tid")

        return AuthenticatedUser(
            subject=str(subject),
            email=claims.get("email") or claims.get("preferred_username"),
            display_name=claims.get("name"),
            tenant_id=str(tenant_id) if tenant_id else None,
            roles=roles,
            scopes=scopes,
            provider=provider,
            issuer=claims.get("iss"),
            audience=self._audience(claims.get("aud")),
            token_id=claims.get("jti"),
            expires_at=utc_from_timestamp(claims.get("exp")),
            claims=claims,
        )

    def _unverified_header(self, token: str) -> dict[str, Any]:
        try:
            header = token.split(".", 2)[0]
            return json.loads(self._b64decode(header))
        except (ValueError, json.JSONDecodeError) as exc:
            raise self._invalid_token("JWT header is invalid.") from exc

    def _b64decode(self, value: str) -> bytes:
        padding = "=" * (-len(value) % 4)
        try:
            return base64.urlsafe_b64decode(value + padding)
        except ValueError as exc:
            raise self._invalid_token("JWT base64 encoding is invalid.") from exc

    def _audience(self, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        if isinstance(value, list):
            return [str(item) for item in value]
        return []

    def _scopes(self, claims: dict[str, Any]) -> set[str]:
        raw_scope = claims.get("scope", "")
        scopes = set(str(raw_scope).split()) if raw_scope else set()
        raw_scp = claims.get("scp", "")
        scopes.update(str(raw_scp).split() if raw_scp else [])
        return scopes

    def _roles(self, claims: dict[str, Any]) -> set[str]:
        values: set[str] = set()
        for key in ["roles", "role", "groups", "realm_access"]:
            raw = claims.get(key)
            if isinstance(raw, str):
                values.add(raw)
            elif isinstance(raw, list):
                values.update(str(item) for item in raw)
            elif isinstance(raw, dict) and isinstance(raw.get("roles"), list):
                values.update(str(item) for item in raw["roles"])
        return values

    def _invalid_token(self, reason: str) -> ApiError:
        return ApiError(
            code="invalid_token",
            message="Bearer token validation failed.",
            status_code=401,
            details={"reason": reason},
        )
