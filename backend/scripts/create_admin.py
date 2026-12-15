#!/usr/bin/env python3
"""
Script para crear un usuario administrador.
Ejecutar: python scripts/create_admin.py
"""

import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

from app.core.config import settings
from app.core.security import get_password_hash
from app.models import User, Role


async def create_admin(email: str, password: str, full_name: str):
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        # Verificar si ya existe
        result = await db.execute(select(User).where(User.email == email))
        existing = result.scalar_one_or_none()

        if existing:
            print(f"⚠️ El usuario {email} ya existe")
            return

        # Obtener rol admin
        result = await db.execute(select(Role).where(Role.name == "admin"))
        admin_role = result.scalar_one_or_none()

        if not admin_role:
            print("❌ Rol 'admin' no encontrado. Ejecuta seed.py primero")
            return

        # Crear usuario
        user = User(
            email=email,
            password_hash=get_password_hash(password),
            full_name=full_name,
            is_active=True,
            is_superuser=True,
            email_verified=True,
        )
        user.roles.append(admin_role)

        db.add(user)
        await db.commit()
        await db.refresh(user)

        print(f"✅ Administrador creado:")
        print(f"   ID: {user.id}")
        print(f"   Email: {user.email}")
        print(f"   Nombre: {user.full_name}")
        print(f"   Superuser: {user.is_superuser}")

    await engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Uso: python scripts/create_admin.py <email> <password> <nombre>")
        print("Ejemplo: python scripts/create_admin.py admin@miempresa.com MiPass123! 'Juan Pérez'")
        sys.exit(1)

    email = sys.argv[1]
    password = sys.argv[2]
    full_name = sys.argv[3]

    if len(password) < 8:
        print("❌ La contraseña debe tener al menos 8 caracteres")
        sys.exit(1)

    asyncio.run(create_admin(email, password, full_name))