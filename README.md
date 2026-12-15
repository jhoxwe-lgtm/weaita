# Weaita POS - Sistema de Gestión de Inventario y Ventas

Sistema completo de punto de venta (POS) y gestión de inventario desarrollado con **React + Vite + TypeScript** (frontend) y **FastAPI + SQLAlchemy + PostgreSQL** (backend).

## 🚀 Características Principales

### 📦 Gestión de Productos
- CRUD completo de productos con SKU, código de barras, precios, impuestos
- Categorías y subcategorías jerárquicas
- Control de stock con alertas de stock bajo
- Movimientos de stock (entradas, salidas, ajustes, transferencias, devoluciones)
- Imágenes múltiples por producto
- Búsqueda por nombre, SKU o código de barras

### 💰 Punto de Venta (POS)
- Interfaz optimizada para venta rápida
- Carrito lateral persistente
- Búsqueda de productos por código de barras (escáner)
- Múltiples métodos de pago (efectivo, tarjeta, transferencia, mixto)
- Cálculo automático de vuelto
- Impresión de tickets (impresoras térmicas ESC/POS + PDF)
- Selección de clientes (consumidor final o registrados)
- Descuentos por línea y globales

### 📋 Ventas e Historial
- Listado paginado y filtrable de ventas
- Detalle completo de cada venta
- Devoluciones parciales o totales
- Estados: completada, cancelada, devuelta
- Reimpresión de tickets

### 🚚 Compras y Proveedores
- Gestión de proveedores (CRUD)
- Órdenes de compra con estados (borrador, enviada, confirmada, parcial, recibida, cancelada)
- Recepción de mercancía con actualización automática de stock
- Costo promedio ponderado automático
- Historial de recepciones

### 📊 Reportes y Dashboard
- **Dashboard**: KPIs en tiempo real (ventas hoy/mes, tickets, productos, stock bajo)
- **Reporte de Ventas**: Por método de pago, categoría, vendedor, hora, día
- **Reporte de Stock**: Valorización, stock bajo, sin stock, top movidos, por categoría
- **Reporte de Ganancias**: Ingreso bruto, COGS, margen bruto, ganancia neta, por categoría/producto
- Exportación a PDF, Excel, CSV
- Gráficos interactivos (Recharts)

### 👥 Usuarios y Permisos
- Autenticación JWT (access + refresh tokens en cookies HttpOnly)
- Control de acceso basado en roles (RBAC)
- Roles predefinidos: Admin, Manager, Cajero, Visor
- Permisos granulares por recurso/acción
- Gestión de usuarios, roles y permisos

### ⚙️ Configuración
- Datos de la empresa (nombre, CUIT, dirección, logo)
- Configuración de impuestos (IVA 21%, 10.5%, Exento, etc.)
- Configuración POS (impresión automática, método de pago por defecto, descuentos)
- Configuración de impresoras (térmicas, A4, PDF)

## 🛠 Stack Tecnológico

### Frontend
| Tecnología | Versión | Uso |
|------------|---------|-----|
| React | 18.3 | UI Library |
| Vite | 5.4 | Build Tool |
| TypeScript | 5.6 | Type Safety |
| Tailwind CSS | 3.4 | Styling |
| React Router | 6.26 | Routing |
| TanStack Query | 5.56 | Server State |
| Zustand | 4.5 | Client State |
| React Hook Form | 7.53 | Forms |
| Zod | 3.23 | Validation |
| Radix UI | 1.1 | Accessible Components |
| Recharts | 2.12 | Charts |
| Lucide React | 0.44 | Icons |
| Sonner | 1.5 | Toasts |

### Backend
| Tecnología | Versión | Uso |
|------------|---------|-----|
| FastAPI | 0.115 | Web Framework |
| SQLAlchemy | 2.0 | ORM (Async) |
| Alembic | 1.13 | Migrations |
| PostgreSQL | 15+ | Database |
| Redis | 7 | Cache / Celery Broker |
| Celery | 5.4 | Background Tasks |
| Pydantic | 2.8 | Validation |
| Python-JOSE | 3.3 | JWT |
| Passlib | 1.7 | Password Hashing |
| ReportLab / WeasyPrint | 4.2 / 61 | PDF Generation |
| OpenPyXL / Pandas | 3.1 / 2.2 | Excel/CSV Export |

### DevOps
- Docker + Docker Compose
- Nginx (Reverse Proxy)
- GitHub Actions (CI/CD)
- Ruff + MyPy + ESLint + Prettier

## 📁 Estructura del Proyecto

```
weaita/
├── docker/                 # Docker configs
├── docs/                   # Documentación
├── frontend/               # React + Vite + TS
│   ├── src/
│   │   ├── app/           # Providers, Routes, Layouts
│   │   ├── features/      # Feature-based modules
│   │   │   ├── auth/      # Autenticación
│   │   │   ├── products/  # Productos, Categorías, Stock
│   │   │   ├── sales/     # POS, Ventas, Devoluciones
│   │   │   ├── purchases/ # Proveedores, Compras
│   │   │   ├── reports/   # Dashboard, Reportes
│   │   │   ├── users/     # Usuarios, Roles
│   │   │   └── settings/  # Configuración
│   │   ├── shared/        # Componentes, hooks, utils compartidos
│   │   └── config/        # Configuración (API, QueryClient, etc.)
│   └── ...
├── backend/                # FastAPI + SQLAlchemy
│   ├── app/
│   │   ├── api/           # Endpoints (v1)
│   │   ├── core/          # Config, DB, Security, Exceptions
│   │   ├── models/        # SQLAlchemy Models
│   │   ├── schemas/       # Pydantic Schemas
│   │   ├── services/      # Business Logic
│   │   ├── repositories/  # Data Access (optional)
│   │   └── tasks/         # Celery Tasks
│   ├── alembic/           # Migrations
│   ├── tests/             # Tests
│   └── scripts/           # Seed, Admin creation
├── docker-compose.yml
├── Makefile
└── README.md
```

## 🚀 Inicio Rápido

### Prerrequisitos
- Docker 24+ y Docker Compose 2+
- O: Node.js 20+, Python 3.11+, PostgreSQL 15+, Redis 7+

### Con Docker (Recomendado)

```bash
# Clonar repositorio
git clone <repo-url>
cd weaita

# Copiar variables de entorno
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# Levantar todo
make dev
# o: docker-compose up --build
```

La aplicación estará disponible en:
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Documentación API**: http://localhost:8000/api/v1/docs

### Desarrollo Local (Sin Docker)

```bash
# Terminal 1 - Base de datos
docker-compose up -d postgres redis

# Terminal 2 - Backend
cd backend
pip install -r requirements/development.txt
cp .env.example .env
alembic upgrade head
python scripts/seed.py
uvicorn app.main:app --reload

# Terminal 3 - Frontend
cd frontend
npm install
cp .env.example .env
npm run dev
```

## 👤 Usuario por Defecto

Tras ejecutar `make db-seed` o `python scripts/seed.py`:

| Email | Contraseña | Rol |
|-------|------------|-----|
| admin@weaita.com | Admin123! | Super Admin |

## 📝 Comandos Útiles

```bash
# Ver todos los comandos
make help

# Base de datos
make db-migrate          # Ejecutar migraciones
make db-migrate-create MSG="add field"  # Nueva migración
make db-seed             # Poblar datos iniciales
make db-reset            # Resetear BD completa

# Testing
make test                # Todos los tests
make test-frontend       # Tests frontend
make test-backend        # Tests backend

# Calidad de código
make lint                # Linters
make format              # Formatear
make type-check          # Type checking

# Docker
make build               # Build imágenes
make logs                # Ver logs
make shell-backend       # Shell en backend
make shell-db            # psql en BD
make clean               # Limpiar todo
```

## 📚 Documentación API

La documentación interactiva de la API está disponible en:
- **Swagger UI**: http://localhost:8000/api/v1/docs
- **ReDoc**: http://localhost:8000/api/v1/redoc
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json

## 🔐 Autenticación

La API usa JWT en cookies HttpOnly:
- **Access Token**: 30 min, en cookie `access_token`
- **Refresh Token**: 7 días, en cookie `refresh_token`

Endpoints de auth:
- `POST /api/v1/auth/login` - Iniciar sesión
- `POST /api/v1/auth/register` - Registrar usuario
- `POST /api/v1/auth/refresh` - Renovar tokens
- `POST /api/v1/auth/logout` - Cerrar sesión
- `GET /api/v1/auth/me` - Usuario actual
- `POST /api/v1/auth/forgot-password` - Solicitar reset
- `POST /api/v1/auth/reset-password` - Resetear contraseña
- `POST /api/v1/auth/change-password` - Cambiar contraseña

## 🗄️ Modelo de Datos

Las principales entidades son:
- **Users, Roles, Permissions** - Autenticación y autorización
- **Products, Categories, StockMovements** - Inventario
- **Sales, SaleItems, Payments, Tickets, Returns** - Ventas
- **Clients** - Clientes
- **Suppliers, PurchaseOrders, PurchaseReceipts** - Compras
- **CompanySettings, TaxConfigs, PosConfigs, PrinterConfigs** - Configuración

Ver `PROJECT_STRUCTURE.md` para el esquema completo de base de datos.

## 🧪 Testing

```bash
# Frontend
cd frontend
npm run test           # Unit tests (Vitest)
npm run test:ui        # UI para tests
npm run test:e2e       # E2E tests (Playwright)
npm run test:coverage  # Cobertura

# Backend
cd backend
pytest                 # Unit + Integration
pytest -v              # Verbose
pytest --cov=app       # Con cobertura
pytest -m "unit"       # Solo unit tests
pytest -m "integration" # Solo integration tests
```

## 📦 Despliegue

### Producción con Docker

```bash
# Build imágenes de producción
make build

# Deploy con docker-compose.prod.yml
docker-compose -f docker-compose.prod.yml up -d
```

### Variables de Entorno de Producción

Asegúrate de configurar en `.env`:
- `ENVIRONMENT=production`
- `DEBUG=false`
- `SECRET_KEY=` (generar con `openssl rand -hex 32`)
- `DATABASE_URL=` (PostgreSQL gestionado)
- `REDIS_URL=` (Redis gestionado)
- `BACKEND_CORS_ORIGINS=["https://tu-dominio.com"]`
- Configuración SMTP real

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -m 'feat: agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

### Convenciones de Commit
- `feat:` Nueva funcionalidad
- `fix:` Corrección de bug
- `docs:` Documentación
- `style:` Formato (sin cambios de lógica)
- `refactor:` Refactorización
- `test:` Tests
- `chore:` Mantenimiento

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver `LICENSE` para más detalles.

## 🆘 Soporte

- **Issues**: [GitHub Issues](https://github.com/tu-usuario/weaita/issues)
- **Documentación**: Ver carpeta `docs/`
- **API Docs**: http://localhost:8000/api/v1/docs

---

**Weaita POS** - Hecho con ❤️ para pequeños y medianos comercios