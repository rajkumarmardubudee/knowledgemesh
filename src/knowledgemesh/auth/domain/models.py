from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AuthProvider(StrEnum):
    JWT = "jwt"
    OAUTH2 = "oauth2"
    OIDC = "oidc"


class Permission(StrEnum):
    READ_KNOWLEDGE = "knowledge:read"
    WRITE_KNOWLEDGE = "knowledge:write"
    RUN_CHAT = "chat:run"
    MANAGE_INGESTION = "ingestion:manage"
    MANAGE_CODE = "code:manage"
    MANAGE_SETTINGS = "settings:manage"
    MANAGE_USERS = "users:manage"


class Role(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    permissions: set[Permission] = Field(default_factory=set)
    description: str | None = None


class AuthenticatedUser(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1)
    email: str | None = None
    display_name: str | None = None
    tenant_id: str | None = None
    roles: set[str] = Field(default_factory=set)
    scopes: set[str] = Field(default_factory=set)
    permissions: set[Permission] = Field(default_factory=set)
    provider: AuthProvider = AuthProvider.JWT
    issuer: str | None = None
    audience: list[str] = Field(default_factory=list)
    token_id: str | None = None
    expires_at: datetime | None = None
    claims: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_admin(self) -> bool:
        return "admin" in self.roles or Permission.MANAGE_USERS in self.permissions


class TokenValidationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user: AuthenticatedUser
    claims: dict[str, Any]
    raw_token: str


class RoleAssignmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: str = Field(min_length=1)
    role: str = Field(min_length=1)


class RoleResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    roles: list[Role]


def utc_from_timestamp(value: int | float | None) -> datetime | None:
    if value is None:
        return None
    return datetime.fromtimestamp(value, tz=UTC)
