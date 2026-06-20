from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer

from knowledgemesh.auth.domain.models import AuthenticatedUser, Permission
from knowledgemesh.core.dependencies import ContainerDep
from knowledgemesh.core.exceptions import ApiError


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    auto_error=False,
)


async def get_current_user(
    request: Request,
    container: ContainerDep,
    token: Annotated[str | None, Depends(oauth2_scheme)],
) -> AuthenticatedUser:
    existing_user = getattr(request.state, "user", None)
    if isinstance(existing_user, AuthenticatedUser):
        return existing_user

    if not token:
        raise ApiError(
            code="authentication_required",
            message="Bearer token is required.",
            status_code=401,
        )

    result = await container.auth_service.validate_bearer_token(token)
    request.state.user = result.user
    request.state.auth_claims = result.claims
    return result.user


CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def require_permissions(
    *permissions: Permission,
) -> Callable[[CurrentUserDep, ContainerDep], AuthenticatedUser]:
    required = set(permissions)

    def dependency(
        user: CurrentUserDep,
        container: ContainerDep,
    ) -> AuthenticatedUser:
        container.auth_service.require_permissions(user, required)
        return user

    return dependency


def require_roles(*roles: str) -> Callable[[CurrentUserDep, ContainerDep], AuthenticatedUser]:
    required = set(roles)

    def dependency(
        user: CurrentUserDep,
        container: ContainerDep,
    ) -> AuthenticatedUser:
        container.auth_service.require_roles(user, required)
        return user

    return dependency
