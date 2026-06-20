from collections import defaultdict

from knowledgemesh.auth.domain.models import AuthenticatedUser, Permission, Role
from knowledgemesh.core.exceptions import ApiError


class RoleManager:
    def __init__(self, roles: dict[str, Role] | None = None) -> None:
        self._roles = roles or default_roles()
        self._assignments: dict[str, set[str]] = defaultdict(set)

    def list_roles(self) -> list[Role]:
        return sorted(self._roles.values(), key=lambda role: role.name)

    def get_role(self, name: str) -> Role:
        role = self._roles.get(name)
        if role is None:
            raise ApiError(
                code="role_not_found",
                message="Role does not exist.",
                status_code=404,
                details={"role": name},
            )
        return role

    def upsert_role(self, role: Role) -> Role:
        self._roles[role.name] = role
        return role

    def delete_role(self, name: str) -> None:
        if name in {"admin", "reader"}:
            raise ApiError(
                code="protected_role",
                message="Built-in protected roles cannot be deleted.",
                status_code=409,
                details={"role": name},
            )
        self._roles.pop(name, None)
        for roles in self._assignments.values():
            roles.discard(name)

    def assign_role(self, subject: str, role_name: str) -> None:
        self.get_role(role_name)
        self._assignments[subject].add(role_name)

    def remove_role(self, subject: str, role_name: str) -> None:
        self._assignments[subject].discard(role_name)

    def enrich_user(self, user: AuthenticatedUser) -> AuthenticatedUser:
        assigned_roles = self._assignments.get(user.subject, set())
        role_names = set(user.roles) | assigned_roles
        permissions: set[Permission] = set(user.permissions)
        for role_name in role_names:
            role = self._roles.get(role_name)
            if role is not None:
                permissions.update(role.permissions)
        return user.model_copy(update={"roles": role_names, "permissions": permissions})

    def require_permissions(
        self,
        user: AuthenticatedUser,
        required: set[Permission],
    ) -> None:
        if not required.issubset(user.permissions):
            missing = sorted(permission.value for permission in required - user.permissions)
            raise ApiError(
                code="permission_denied",
                message="User does not have the required permission.",
                status_code=403,
                details={"missing_permissions": missing},
            )

    def require_roles(self, user: AuthenticatedUser, required: set[str]) -> None:
        if not required.intersection(user.roles):
            raise ApiError(
                code="role_required",
                message="User does not have an accepted role.",
                status_code=403,
                details={"accepted_roles": sorted(required)},
            )


def default_roles() -> dict[str, Role]:
    return {
        "admin": Role(
            name="admin",
            description="Full platform administration.",
            permissions=set(Permission),
        ),
        "engineer": Role(
            name="engineer",
            description="Knowledge, chat, ingestion, and code intelligence workflows.",
            permissions={
                Permission.READ_KNOWLEDGE,
                Permission.WRITE_KNOWLEDGE,
                Permission.RUN_CHAT,
                Permission.MANAGE_INGESTION,
                Permission.MANAGE_CODE,
            },
        ),
        "analyst": Role(
            name="analyst",
            description="Chat and knowledge retrieval access.",
            permissions={Permission.READ_KNOWLEDGE, Permission.RUN_CHAT},
        ),
        "reader": Role(
            name="reader",
            description="Read-only knowledge access.",
            permissions={Permission.READ_KNOWLEDGE},
        ),
    }
