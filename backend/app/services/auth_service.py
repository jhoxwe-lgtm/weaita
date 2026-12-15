from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone, timedelta
import uuid

from app.core.config import settings
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    create_tokens,
    get_password_reset_token,
    verify_password_reset_token,
)
from app.models.user import User, Role
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse, PermissionResponse, RoleResponse


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def authenticate(self, email: str, password: str) -> User | None:
        result = await self.db.execute(select(User).where(User.email == email, User.is_active == True))
        user = result.scalar_one_or_none()

        if not user or not verify_password(password, user.password_hash):
            return None

        return user

    async def login(self, user: User) -> TokenResponse:
        # Update last login
        user.last_login = datetime.now(timezone.utc)
        await self.db.commit()

        # Get permissions
        permissions = []
        for role in user.roles:
            for perm in role.permissions:
                permissions.append(perm)

        # Create tokens
        access_token, refresh_token = create_tokens(str(user.id), user.email)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
            permissions=[PermissionResponse.model_validate(p) for p in permissions],
        )

    async def register(self, data: RegisterRequest) -> TokenResponse:
        # Check email exists
        result = await self.db.execute(select(User).where(User.email == data.email))
        if result.scalar_one_or_none():
            raise ValueError("El email ya está registrado")

        # Create user
        user = User(
            email=data.email,
            password_hash=get_password_hash(data.password),
            full_name=data.full_name,
            phone=data.phone,
        )
        self.db.add(user)
        await self.db.flush()

        # Assign default role (cashier)
        from app.models.user import Role
        result = await self.db.execute(select(Role).where(Role.name == "cashier"))
        default_role = result.scalar_one_or_none()
        if default_role:
            user.roles.append(default_role)

        await self.db.commit()

        # Reload user with roles and permissions
        from sqlalchemy.orm import selectinload
        result = await self.db.execute(
            select(User).options(selectinload(User.roles).selectinload(Role.permissions)).where(User.id == user.id)
        )
        user = result.scalar_one()

        # Get permissions
        permissions = []
        for role in user.roles:
            for perm in role.permissions:
                permissions.append(perm)

        # Create tokens
        access_token, refresh_token = create_tokens(str(user.id), user.email)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
            permissions=[PermissionResponse.model_validate(p) for p in permissions],
        )

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        from app.core.security import decode_token
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ValueError("Token de actualización inválido")

        user_id = payload.get("sub")
        result = await self.db.execute(select(User).where(User.id == user_id, User.is_active == True))
        user = result.scalar_one_or_none()

        if not user:
            raise ValueError("Usuario no encontrado")

        # Get permissions
        permissions = []
        for role in user.roles:
            for perm in role.permissions:
                permissions.append(perm)

        # Create new tokens
        access_token, new_refresh_token = create_tokens(str(user.id), user.email)

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
            permissions=[PermissionResponse.model_validate(p) for p in permissions],
        )

    async def change_password(self, user: User, current_password: str, new_password: str) -> None:
        if not verify_password(current_password, user.password_hash):
            raise ValueError("Contraseña actual incorrecta")

        user.password_hash = get_password_hash(new_password)
        await self.db.commit()

    async def request_password_reset(self, email: str) -> str | None:
        result = await self.db.execute(select(User).where(User.email == email, User.is_active == True))
        user = result.scalar_one_or_none()

        if not user:
            return None

        reset_token = get_password_reset_token(user.email)
        user.password_reset_token = reset_token
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(hours=1)
        await self.db.commit()

        # TODO: Send email with reset_token
        return reset_token

    async def reset_password(self, token: str, new_password: str) -> bool:
        email = verify_password_reset_token(token)
        if not email:
            return False

        result = await self.db.execute(select(User).where(User.email == email, User.is_active == True))
        user = result.scalar_one_or_none()

        if not user or user.password_reset_token != token:
            return False

        if user.password_reset_expires and user.password_reset_expires < datetime.now(timezone.utc):
            return False

        user.password_hash = get_password_hash(new_password)
        user.password_reset_token = None
        user.password_reset_expires = None
        await self.db.commit()

        return True

    async def get_user_permissions(self, user: User) -> list[PermissionResponse]:
        permissions = []
        for role in user.roles:
            for perm in role.permissions:
                permissions.append(perm)
        return [PermissionResponse.model_validate(p) for p in permissions]

    async def update_profile(self, user: User, full_name: str | None = None, phone: str | None = None, avatar_url: str | None = None) -> User:
        if full_name is not None:
            user.full_name = full_name
        if phone is not None:
            user.phone = phone
        if avatar_url is not None:
            user.avatar_url = avatar_url

        await self.db.commit()
        await self.db.refresh(user)
        return user