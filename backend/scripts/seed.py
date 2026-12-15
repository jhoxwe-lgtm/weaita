#!/usr/bin/env python3
"""
Script de seed para poblar la base de datos con datos iniciales.
Ejecutar: python scripts/seed.py
"""

import asyncio
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import uuid
from decimal import Decimal
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import get_password_hash
from app.models import (
    Base,
    User,
    Role,
    Permission,
    Category,
    Product,
    TaxConfig,
    CompanySettings,
    PosConfig,
    PrinterConfig,
)


async def seed_database():
    engine = create_async_engine(settings.DATABASE_URL, echo=True)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        print("🌱 Iniciando seed de base de datos...")

        # ===========================================
        # PERMISOS
        # ===========================================
        permissions_data = [
            # Dashboard
            ("dashboard:read", "Ver dashboard", "dashboard", "read"),
            # Usuarios
            ("users:read", "Ver usuarios", "users", "read"),
            ("users:write", "Crear/editar usuarios", "users", "write"),
            ("users:delete", "Eliminar usuarios", "users", "delete"),
            # Roles
            ("roles:read", "Ver roles", "roles", "read"),
            ("roles:write", "Crear/editar roles", "roles", "write"),
            ("roles:delete", "Eliminar roles", "roles", "delete"),
            # Productos
            ("products:read", "Ver productos", "products", "read"),
            ("products:write", "Crear/editar productos", "products", "write"),
            ("products:delete", "Eliminar productos", "products", "delete"),
            # Categorías
            ("categories:read", "Ver categorías", "categories", "read"),
            ("categories:write", "Crear/editar categorías", "categories", "write"),
            # Stock
            ("stock:read", "Ver movimientos de stock", "stock", "read"),
            ("stock:write", "Ajustar stock", "stock", "write"),
            # Ventas
            ("sales:read", "Ver ventas", "sales", "read"),
            ("sales:create", "Crear ventas (POS)", "sales", "create"),
            ("sales:write", "Editar ventas", "sales", "write"),
            ("sales:delete", "Cancelar ventas", "sales", "delete"),
            # Devoluciones
            ("returns:read", "Ver devoluciones", "returns", "read"),
            ("returns:write", "Procesar devoluciones", "returns", "write"),
            # Clientes
            ("clients:read", "Ver clientes", "clients", "read"),
            ("clients:write", "Crear/editar clientes", "clients", "write"),
            # Compras
            ("purchases:read", "Ver compras", "purchases", "read"),
            ("purchases:write", "Crear/editar compras", "purchases", "write"),
            # Proveedores
            ("suppliers:read", "Ver proveedores", "suppliers", "read"),
            ("suppliers:write", "Crear/editar proveedores", "suppliers", "write"),
            # Reportes
            ("reports:sales", "Ver reporte de ventas", "reports", "sales"),
            ("reports:stock", "Ver reporte de stock", "reports", "stock"),
            ("reports:profit", "Ver reporte de ganancias", "reports", "profit"),
            ("reports:custom", "Ver reporte personalizado", "reports", "custom"),
            # Configuración
            ("settings:read", "Ver configuración", "settings", "read"),
            ("settings:write", "Editar configuración", "settings", "write"),
        ]

        result = await db.execute(select(Permission))
        permissions = {p.name: p for p in result.scalars().all()}
        created_perms = 0
        for name, desc, resource, action in permissions_data:
            if name in permissions:
                continue
            perm = Permission(name=name, description=desc, resource=resource, action=action)
            db.add(perm)
            permissions[name] = perm
            created_perms += 1

        await db.flush()
        print(f"✅ {created_perms} permisos creados ({len(permissions)} totales)")

        # ===========================================
        # ROLES
        # ===========================================
        roles_data = [
            ("admin", "Administrador del sistema - acceso total", [
                "dashboard:read",
                "users:read", "users:write", "users:delete",
                "roles:read", "roles:write", "roles:delete",
                "products:read", "products:write", "products:delete",
                "categories:read", "categories:write",
                "stock:read", "stock:write",
                "sales:read", "sales:create", "sales:write", "sales:delete",
                "returns:read", "returns:write",
                "clients:read", "clients:write",
                "purchases:read", "purchases:write",
                "suppliers:read", "suppliers:write",
                "reports:sales", "reports:stock", "reports:profit", "reports:custom",
                "settings:read", "settings:write",
            ]),
            ("manager", "Gerente - gestión completa sin admin", [
                "dashboard:read",
                "users:read",
                "products:read", "products:write",
                "categories:read", "categories:write",
                "stock:read", "stock:write",
                "sales:read", "sales:create",
                "returns:read", "returns:write",
                "clients:read", "clients:write",
                "purchases:read", "purchases:write",
                "suppliers:read", "suppliers:write",
                "reports:sales", "reports:stock", "reports:profit",
                "settings:read",
            ]),
            ("cashier", "Cajero - solo ventas y consulta", [
                "dashboard:read",
                "products:read",
                "sales:read", "sales:create",
                "returns:read",
                "clients:read",
            ]),
            ("viewer", "Visor - solo lectura", [
                "dashboard:read",
                "products:read",
                "sales:read",
                "clients:read",
                "purchases:read",
                "suppliers:read",
                "reports:sales", "reports:stock",
            ]),
        ]

        result = await db.execute(select(Role))
        roles = {r.name: r for r in result.scalars().all()}
        created_roles = 0
        for name, desc, perm_names in roles_data:
            role = roles.get(name)
            if role is None:
                role = Role(name=name, description=desc, is_system=True)
                db.add(role)
                roles[name] = role
                created_roles += 1
            current_perms = {p.name for p in role.permissions}
            for perm_name in perm_names:
                if perm_name in permissions and perm_name not in current_perms:
                    role.permissions.append(permissions[perm_name])

        await db.flush()
        print(f"✅ {created_roles} roles creados ({len(roles)} totales)")

        # ===========================================
        # USUARIO ADMIN
        # ===========================================
        result = await db.execute(select(User).where(User.email == "admin@weaita.com"))
        admin_user = result.scalar_one_or_none()
        if admin_user is None:
            admin_user = User(
                email="admin@weaita.com",
                password_hash=get_password_hash("Admin123!"),
                full_name="Administrador Weaita",
                is_active=True,
                is_superuser=True,
                email_verified=True,
            )
            db.add(admin_user)
            print("✅ Usuario admin creado (admin@weaita.com / Admin123!)")
        else:
            print("ℹ️ Usuario admin ya existe; no se modifica")
        if all(r.name != "admin" for r in admin_user.roles):
            admin_user.roles.append(roles["admin"])
        await db.flush()

        # ===========================================
        # CONFIGURACIÓN EMPRESA
        # ===========================================
        result = await db.execute(select(CompanySettings).limit(1))
        if result.scalar_one_or_none() is None:
            company = CompanySettings(
                name="Weaita POS",
                trade_name="Weaita",
                tax_id="20-12345678-9",
                address="Av. Siempre Viva 123",
                phone="+54 11 1234-5678",
                email="info@weaita.com",
                website="https://weaita.com",
                default_tax_rate=Decimal("21.00"),
                currency="ARS",
                timezone="America/Argentina/Buenos_Aires",
                invoice_prefix="V",
                purchase_prefix="OC",
            )
            db.add(company)
            print("✅ Configuración de empresa creada")
        else:
            print("ℹ️ Configuración de empresa ya existe; no se modifica")

        # ===========================================
        # IMPUESTOS
        # ===========================================
        taxes = [
            TaxConfig(name="IVA 21%", rate=Decimal("21.00"), description="IVA General", is_default=True, is_active=True),
            TaxConfig(name="IVA 10.5%", rate=Decimal("10.50"), description="IVA Reducido", is_active=True),
            TaxConfig(name="IVA 27%", rate=Decimal("27.00"), description="IVA Incrementado", is_active=True),
            TaxConfig(name="Exento", rate=Decimal("0.00"), description="Operaciones exentas", is_active=True),
            TaxConfig(name="No Gravado", rate=Decimal("0.00"), description="Operaciones no gravadas", is_active=True),
        ]
        result = await db.execute(select(TaxConfig.name))
        existing_taxes = set(result.scalars().all())
        created_taxes = 0
        for tax in taxes:
            if tax.name in existing_taxes:
                continue
            db.add(tax)
            created_taxes += 1
        print(f"✅ {created_taxes} configuraciones de impuestos creadas")

        # ===========================================
        # CONFIGURACIÓN POS
        # ===========================================
        result = await db.execute(select(PosConfig).limit(1))
        if result.scalar_one_or_none() is None:
            pos_config = PosConfig(
                auto_print_ticket=True,
                default_payment_method="cash",
                allow_discount=True,
                max_discount_percent=Decimal("100"),
                require_client=False,
                quick_products_enabled=True,
            )
            db.add(pos_config)
            print("✅ Configuración POS creada")
        else:
            print("ℹ️ Configuración POS ya existe; no se modifica")

        # ===========================================
        # IMPRESORA POR DEFECTO
        # ===========================================
        result = await db.execute(select(PrinterConfig).limit(1))
        if result.scalar_one_or_none() is None:
            printer = PrinterConfig(
                name="Impresora Térmica Predeterminada",
                type="thermal",
                connection_type="network",
                ip_address="192.168.1.100",
                port=9100,
                paper_width=80,
                is_default=True,
                is_active=True,
            )
            db.add(printer)
            print("✅ Configuración de impresora creada")
        else:
            print("ℹ️ Configuración de impresora ya existe; no se modifica")

        # ===========================================
        # CATEGORÍAS DE EJEMPLO
        # ===========================================
        categories_data = [
            ("Bebidas", None, 1),
            ("  Gaseosas", "Bebidas", 1),
            ("  Agua", "Bebidas", 2),
            ("  Jugos", "Bebidas", 3),
            ("Alimentos", None, 2),
            ("  Snacks", "Alimentos", 1),
            ("  Golosinas", "Alimentos", 2),
            ("  Lácteos", "Alimentos", 3),
            ("Limpieza", None, 3),
            ("  Detergentes", "Limpieza", 1),
            ("  Papel", "Limpieza", 2),
            ("Electrónicos", None, 4),
            ("  Accesorios", "Electrónicos", 1),
            ("  Cables", "Electrónicos", 2),
        ]

        result = await db.execute(select(Category))
        category_map = {c.name: c.id for c in result.scalars().all()}
        created_categories = 0
        for name, parent_name, sort_order in categories_data:
            cat_name = name.strip()
            if cat_name in category_map:
                continue
            parent_id = category_map.get(parent_name) if parent_name else None
            cat = Category(
                name=cat_name,
                parent_id=parent_id,
                is_active=True,
                sort_order=sort_order,
            )
            db.add(cat)
            await db.flush()
            category_map[cat_name] = cat.id
            created_categories += 1

        print(f"✅ {created_categories} categorías creadas ({len(category_map)} totales)")

        # ===========================================
        # PRODUCTOS DE EJEMPLO
        # ===========================================
        products_data = [
            # Bebidas > Gaseosas
            ("COCA-500", "7790070001234", "Coca Cola 500ml", "Gaseosas", Decimal("350.00"), Decimal("550.00"), Decimal("21.00"), 50, 10, "unidad"),
            ("COCA-1.5", "7790070001241", "Coca Cola 1.5L", "Gaseosas", Decimal("500.00"), Decimal("850.00"), Decimal("21.00"), 30, 5, "unidad"),
            ("SPRITE-500", "7790070001258", "Sprite 500ml", "Gaseosas", Decimal("330.00"), Decimal("520.00"), Decimal("21.00"), 40, 10, "unidad"),
            ("FANTA-500", "7790070001265", "Fanta Naranja 500ml", "Gaseosas", Decimal("330.00"), Decimal("520.00"), Decimal("21.00"), 35, 10, "unidad"),
            # Bebidas > Agua
            ("AGUA-500", "7790070001272", "Agua Mineral 500ml", "Agua", Decimal("150.00"), Decimal("280.00"), Decimal("21.00"), 100, 20, "unidad"),
            ("AGUA-1.5", "7790070001289", "Agua Mineral 1.5L", "Agua", Decimal("220.00"), Decimal("400.00"), Decimal("21.00"), 60, 10, "unidad"),
            # Bebidas > Jugos
            ("JUGO-NAR", "7790070001296", "Jugo Naranja 1L", "Jugos", Decimal("400.00"), Decimal("680.00"), Decimal("21.00"), 25, 5, "unidad"),
            ("JUGO-MAN", "7790070001302", "Jugo Manzana 1L", "Jugos", Decimal("380.00"), Decimal("650.00"), Decimal("21.00"), 20, 5, "unidad"),
            # Alimentos > Snacks
            ("PAPAS-CLA", "7790070001319", "Papas Clásicas 120g", "Snacks", Decimal("280.00"), Decimal("480.00"), Decimal("21.00"), 45, 10, "unidad"),
            ("PAPAS-QUE", "7790070001326", "Papas Queso 120g", "Snacks", Decimal("290.00"), Decimal("500.00"), Decimal("21.00"), 40, 10, "unidad"),
            ("MANI-SAL", "7790070001333", "Maní Salado 100g", "Snacks", Decimal("200.00"), Decimal("350.00"), Decimal("21.00"), 50, 15, "unidad"),
            # Alimentos > Golosinas
            ("CHUPA-CHU", "7790070001340", "Chupetín Surtido", "Golosinas", Decimal("50.00"), Decimal("120.00"), Decimal("21.00"), 200, 50, "unidad"),
            ("CARAMELOS", "7790070001357", "Caramelos Menta 50u", "Golosinas", Decimal("180.00"), Decimal("320.00"), Decimal("21.00"), 30, 10, "unidad"),
            ("CHOCOLATE", "7790070001364", "Chocolate con Leche 80g", "Golosinas", Decimal("350.00"), Decimal("600.00"), Decimal("21.00"), 25, 5, "unidad"),
            # Alimentos > Lácteos
            ("LECHE-1L", "7790070001371", "Leche Entera 1L", "Lácteos", Decimal("450.00"), Decimal("720.00"), Decimal("10.50"), 40, 10, "unidad"),
            ("YOGUR", "7790070001388", "Yogur Natural 170g", "Lácteos", Decimal("180.00"), Decimal("300.00"), Decimal("10.50"), 30, 10, "unidad"),
            # Limpieza > Detergentes
            ("DETER-LIQ", "7790070001395", "Detergente Líquido 900ml", "Detergentes", Decimal("600.00"), Decimal("950.00"), Decimal("21.00"), 20, 5, "unidad"),
            ("DETER-POL", "7790070001401", "Detergente Polvo 800g", "Detergentes", Decimal("480.00"), Decimal("780.00"), Decimal("21.00"), 25, 5, "unidad"),
            ("SUAVIZANTE", "7790070001418", "Suavizante 900ml", "Detergentes", Decimal("450.00"), Decimal("720.00"), Decimal("21.00"), 15, 5, "unidad"),
            # Limpieza > Papel
            ("PAPEL-HIG", "7790070001425", "Papel Higiénico 4u", "Papel", Decimal("350.00"), Decimal("580.00"), Decimal("21.00"), 40, 10, "unidad"),
            ("SERVILLETAS", "7790070001432", "Servilletas 100u", "Papel", Decimal("180.00"), Decimal("300.00"), Decimal("21.00"), 30, 10, "unidad"),
            # Electrónicos > Accesorios
            ("CARGADOR-USB", "7790070001449", "Cargador USB-C 20W", "Accesorios", Decimal("1200.00"), Decimal("2200.00"), Decimal("21.00"), 10, 3, "unidad"),
            ("AURICULARES", "7790070001456", "Auriculares Inalámbricos", "Accesorios", Decimal("2500.00"), Decimal("4500.00"), Decimal("21.00"), 8, 2, "unidad"),
            # Electrónicos > Cables
            ("CABLE-USB-C", "7790070001463", "Cable USB-C 1m", "Cables", Decimal("400.00"), Decimal("750.00"), Decimal("21.00"), 20, 5, "unidad"),
            ("CABLE-HDMI", "7790070001470", "Cable HDMI 2m", "Cables", Decimal("600.00"), Decimal("1100.00"), Decimal("21.00"), 15, 3, "unidad"),
        ]

        result = await db.execute(select(Product.sku))
        existing_skus = set(result.scalars().all())
        created_products = 0
        for sku, barcode, name, cat_name, cost, sale, tax, stock, min_stock, unit in products_data:
            if sku in existing_skus:
                continue
            cat_id = category_map.get(cat_name)
            if not cat_id:
                print(f"⚠️ Categoría no encontrada: {cat_name}")
                continue

            product = Product(
                sku=sku,
                barcode=barcode,
                name=name,
                category_id=cat_id,
                cost_price=cost,
                sale_price=sale,
                tax_rate=tax,
                stock_quantity=stock,
                min_stock_level=min_stock,
                unit=unit,
                track_stock=True,
                is_active=True,
            )
            db.add(product)
            created_products += 1

        print(f"✅ {created_products} productos creados ({len(existing_skus) + created_products} totales)")

        # ===========================================
        # COMMIT FINAL
        # ===========================================
        await db.commit()
        print("\n🎉 Seed completado exitosamente!")
        print("\n📋 Credenciales por defecto:")
        print("   Email: admin@weaita.com")
        print("   Password: Admin123!")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())