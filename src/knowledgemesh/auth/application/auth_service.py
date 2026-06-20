from knowledgemesh.auth.application.rbac import RoleManager
from knowledgemesh.auth.application.token_validator import TokenValidator
from knowledgemesh.auth.domain.models import (
    AuthenticatedUser,
    Permission,
    Role,
    TokenValidationResult,
)
from knowledgemesh.auth.infrastructure.oidc import OidcMetadataClient


class AuthService:
    def __init__(
        self,
        *,
        token_validator: TokenValidator,
        role_manager: RoleManager,
        oidc_client: OidcMetadataClient,
    ) -> None:
        self._token_validator = token_validator
        self._role_manager = role_manager
        self._oidc_client = oidc_client

    async def validate_bearer_token(self, token: str) -> TokenValidationResult:
        return await self._token_validator.validate(token)

    def list_roles(self) -> list[Role]:
        return self._role_manager.list_roles()

    def upsert_role(self, role: Role) -> Role:
        return self._role_manager.upsert_role(role)

    def delete_role(self, name: str) -> None:
        self._role_manager.delete_role(name)

    def assign_role(self, subject: str, role: str) -> None:
        self._role_manager.assign_role(subject, role)

    def remove_role(self, subject: str, role: str) -> None:
        self._role_manager.remove_role(subject, role)

    def require_permissions(
        self,
        user: AuthenticatedUser,
        required: set[Permission],
    ) -> None:
        self._role_manager.require_permissions(user, required)

    def require_roles(self, user: AuthenticatedUser, required: set[str]) -> None:
        self._role_manager.require_roles(user, required)

    async def close(self) -> None:
        await self._oidc_client.close()
