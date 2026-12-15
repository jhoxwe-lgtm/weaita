from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from typing import List
import uuid

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_permission, get_pagination, PaginationParams
from app.models.user import User, Role, Permission
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserListParams,
    RoleCreate,
    RoleUpdate,
    RoleResponse,
    PermissionCreate,
    PermissionUpdate,
    PermissionResponse,
)
from app.schemas.common import PaginatedResponse, Message

router = APIRouter()


# Roles
@router.get("/roles", response_model=List[RoleResponse])
async def list_roles(
    current_user: User = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Role).options(selectinload(Role.permissions)).order_by(Role.name)
    )
    roles = result.scalars().all()
    return [RoleResponse.model_validate(r) for r in roles]


@router.post("/roles", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    data: RoleCreate,
    current_user: User = Depends(require_permission("roles:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Role).where(Role.name == data.name))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre del rol ya existe",
        )

    role = Role(name=data.name, description=data.description)
    if data.permission_ids:
        result = await db.execute(select(Permission).where(Permission.id.in_(data.permission_ids)))
        role.permissions = list(result.scalars().all())

    db.add(role)
    await db.commit()
    await db.refresh(role, attribute_names=["permissions"])
    return RoleResponse.model_validate(role)


@router.get("/roles/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: uuid.UUID,
    current_user: User = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id)
    )
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rol no encontrado",
        )

    return RoleResponse.model_validate(role)


@router.patch("/roles/{role_id}", response_model=RoleResponse)
async def update_role(
    role_id: uuid.UUID,
    data: RoleUpdate,
    current_user: User = Depends(require_permission("roles:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id)
    )
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rol no encontrado",
        )

    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede modificar un rol del sistema",
        )

    if data.name is not None:
        result = await db.execute(select(Role).where(Role.name == data.name, Role.id != role_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El nombre del rol ya existe",
            )
        role.name = data.name

    if data.description is not None:
        role.description = data.description
    if data.permission_ids is not None:
        result = await db.execute(select(Permission).where(Permission.id.in_(data.permission_ids)))
        role.permissions = list(result.scalars().all())

    await db.commit()
    await db.refresh(role, attribute_names=["permissions"])
    return RoleResponse.model_validate(role)


@router.delete("/roles/{role_id}", response_model=Message)
async def delete_role(
    role_id: uuid.UUID,
    current_user: User = Depends(require_permission("roles:delete")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rol no encontrado",
        )

    if role.is_system:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar un rol del sistema",
        )

    await db.delete(role)
    await db.commit()
    return Message(message="Rol eliminado correctamente")


# Permissions
@router.get("/permissions", response_model=List[PermissionResponse])
async def list_permissions(
    current_user: User = Depends(require_permission("roles:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Permission).order_by(Permission.resource, Permission.action))
    permissions = result.scalars().all()
    return [PermissionResponse.model_validate(p) for p in permissions]


@router.post("/permissions", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
async def create_permission(
    data: PermissionCreate,
    current_user: User = Depends(require_permission("roles:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Permission).where(Permission.name == data.name))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El permiso ya existe",
        )

    permission = Permission(**data.model_dump())
    db.add(permission)
    await db.commit()
    await db.refresh(permission)
    return PermissionResponse.model_validate(permission)


# Users
@router.get("", response_model=PaginatedResponse[UserResponse])
async def list_users(
    params: UserListParams = Depends(),
    pagination: PaginationParams = Depends(get_pagination),
    current_user: User = Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(User).options(selectinload(User.roles).selectinload(Role.permissions))

    if params.search:
        query = query.where(
            or_(
                User.full_name.ilike(f"%{params.search}%"),
                User.email.ilike(f"%{params.search}%"),
            )
        )
    if params.is_active is not None:
        query = query.where(User.is_active == params.is_active)
    if params.role_id:
        query = query.join(User.roles).where(Role.id == params.role_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.offset(pagination.offset).limit(pagination.limit).order_by(User.created_at.desc())
    result = await db.execute(query)
    users = result.scalars().all()

    return PaginatedResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    current_user: User = Depends(require_permission("users:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El email ya está registrado",
        )

    from app.core.security import get_password_hash
    user = User(
        email=data.email,
        password_hash=get_password_hash(data.password),
        full_name=data.full_name,
        phone=data.phone,
        is_active=data.is_active,
    )

    if data.role_ids:
        result = await db.execute(select(Role).where(Role.id.in_(data.role_ids)))
        roles = result.scalars().all()
        user.roles.extend(roles)

    db.add(user)
    await db.commit()
    await db.refresh(user, attribute_names=["roles"])

    return UserResponse.model_validate(user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_permission("users:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    return UserResponse.model_validate(user)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    data: UserUpdate,
    current_user: User = Depends(require_permission("users:write")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).options(selectinload(User.roles)).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    if user.id == current_user.id and data.is_active is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes desactivar tu propio usuario",
        )

    if data.email is not None:
        result = await db.execute(select(User).where(User.email == data.email, User.id != user_id))
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El email ya está en uso",
            )
        user.email = data.email

    if data.full_name is not None:
        user.full_name = data.full_name
    if data.phone is not None:
        user.phone = data.phone
    if data.avatar_url is not None:
        user.avatar_url = data.avatar_url
    if data.is_active is not None:
        user.is_active = data.is_active
    if data.role_ids is not None:
        result = await db.execute(select(Role).where(Role.id.in_(data.role_ids)))
        user.roles = list(result.scalars().all())

    await db.commit()
    await db.refresh(user, attribute_names=["roles"])
    return UserResponse.model_validate(user)


@router.delete("/{user_id}", response_model=Message)
async def delete_user(
    user_id: uuid.UUID,
    current_user: User = Depends(require_permission("users:delete")),
    db: AsyncSession = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes eliminar tu propio usuario",
        )

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado",
        )

    await db.delete(user)
    await db.commit()
    return Message(message="Usuario eliminado correctamente")
