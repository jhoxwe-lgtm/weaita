from typing import Generator, Optional
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user, get_current_active_user, decode_token
from app.models.user import User, Permission
from app.core.config import settings


def get_db_session() -> Generator[AsyncSession, None, None]:
    """Dependency for getting DB session"""
    return get_db()


async def get_current_user_optional(
    request: Request,
) -> Optional[User]:
    """Get current user if token is valid, otherwise return None"""
    from app.core.security import get_current_user as _get_current_user
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ", 1)[1]
    if not token:
        return None
    try:
        from app.core.database import get_db
        async for db in get_db():
            return await _get_current_user(request, token, db)
    except Exception:
        return None


def require_permission(permission: str):
    """Dependency factory for requiring a specific permission"""

    async def permission_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.is_superuser:
            return current_user

        # Check if user has the permission through roles
        user_permissions = {perm.name for role in current_user.roles for perm in role.permissions}

        if permission not in user_permissions and "*:*" not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permiso requerido: {permission}",
            )
        return current_user

    return permission_checker


def require_role(role: str):
    """Dependency factory for requiring a specific role"""

    async def role_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.is_superuser:
            return current_user

        user_roles = {r.name for r in current_user.roles}
        if role not in user_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Rol requerido: {role}",
            )
        return current_user

    return role_checker


def require_any_permission(*permissions: str):
    """Dependency factory for requiring any of the given permissions"""

    async def permission_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.is_superuser:
            return current_user

        user_permissions = set()
        for r in current_user.roles:
            for p in r.permissions:
                user_permissions.add(p.name)

        if not any(p in user_permissions for p in permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere uno de estos permisos: {', '.join(permissions)}",
            )
        return current_user

    return permission_checker


class PaginationParams:
    def __init__(
        self,
        page: int = 1,
        page_size: int = 20,
    ):
        self.page = max(1, page)
        self.page_size = min(max(1, page_size), 100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def get_pagination(
    page: int = 1,
    page_size: int = 20,
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)