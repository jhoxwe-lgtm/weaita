#!/usr/bin/env python3
"""
Script para backup de la base de datos.
Ejecutar: python scripts/backup_db.py
"""

import asyncio
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from app.core.config import settings


async def backup_database():
    # Parse DATABASE_URL
    # postgresql+asyncpg://user:pass@host:port/db
    url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    
    # Create backup directory
    backup_dir = Path("backups")
    backup_dir.mkdir(exist_ok=True)
    
    # Generate filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"weaita_backup_{timestamp}.sql"
    filepath = backup_dir / filename
    
    # Run pg_dump
    cmd = [
        "pg_dump",
        url,
        "--no-owner",
        "--no-privileges",
        "--clean",
        "--if-exists",
        "-f", str(filepath),
    ]
    
    try:
        print(f"🗄️  Iniciando backup a {filepath}...")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✅ Backup completado: {filepath}")
        print(f"📦 Tamaño: {filepath.stat().st_size / 1024:.1f} KB")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error en backup: {e.stderr}")
        sys.exit(1)
    except FileNotFoundError:
        print("❌ pg_dump no encontrado. Instala postgresql-client")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(backup_database())