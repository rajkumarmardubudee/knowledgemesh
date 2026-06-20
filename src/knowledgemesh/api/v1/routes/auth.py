from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, ConfigDict

from knowledgemesh.auth.dependencies import CurrentUserDep, require_permissions
from knowledgemesh.auth.domain.models import (
    AuthenticatedUser,
    Permission,
    Role,
    RoleAssignmentRequest,
    RoleResponse,
)
from knowledgemesh.core.dependencies import ContainerDep


router = APIRouter()


class AuthStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    issuer: str | None = None
    audience: str | None = None
    oidc_enabled: bool


@router.get("/status", response_model=AuthStatusResponse)
async def auth_status(container: ContainerDep) -> AuthStatusResponse:
    settings = container.settings
    return AuthStatusResponse(
        enabled=settings.auth_enabled,
        issuer=settings.auth_issuer,
        audience=settings.auth_audience,
        oidc_enabled=bool(settings.auth_oidc_discovery_url or settings.auth_jwks_url),
    )


@router.get("/me", response_model=AuthenticatedUser)
async def current_user(user: CurrentUserDep) -> AuthenticatedUser:
    return user


@router.get("/roles", response_model=RoleResponse)
async def list_roles(
    container: ContainerDep,
    _user: Annotated[
        AuthenticatedUser,
        Depends(require_permissions(Permission.MANAGE_USERS)),
    ],
) -> RoleResponse:
    return RoleResponse(roles=container.auth_service.list_roles())


@router.put("/roles/{role_name}", response_model=Role)
async def upsert_role(
    role_name: str,
    role: Role,
    container: ContainerDep,
    _user: Annotated[
        AuthenticatedUser,
        Depends(require_permissions(Permission.MANAGE_USERS)),
    ],
) -> Role:
    return container.auth_service.upsert_role(role.model_copy(update={"name": role_name}))


@router.delete("/roles/{role_name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_name: str,
    container: ContainerDep,
    _user: Annotated[
        AuthenticatedUser,
        Depends(require_permissions(Permission.MANAGE_USERS)),
    ],
) -> Response:
    container.auth_service.delete_role(role_name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/roles/assignments", status_code=status.HTTP_204_NO_CONTENT)
async def assign_role(
    request: RoleAssignmentRequest,
    container: ContainerDep,
    _user: Annotated[
        AuthenticatedUser,
        Depends(require_permissions(Permission.MANAGE_USERS)),
    ],
) -> Response:
    container.auth_service.assign_role(subject=request.subject, role=request.role)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/roles/assignments", status_code=status.HTTP_204_NO_CONTENT)
async def remove_role(
    request: RoleAssignmentRequest,
    container: ContainerDep,
    _user: Annotated[
        AuthenticatedUser,
        Depends(require_permissions(Permission.MANAGE_USERS)),
    ],
) -> Response:
    container.auth_service.remove_role(subject=request.subject, role=request.role)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
