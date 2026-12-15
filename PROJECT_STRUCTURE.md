# Estructura del Proyecto: Sistema de Gestión de Inventario y Ventas

## Stack Tecnológico
- **Frontend**: React 18 + Vite + TypeScript + Tailwind CSS
- **Backend**: Python 3.11+ + FastAPI + SQLAlchemy 2.0 + Alembic
- **Base de Datos**: PostgreSQL 15+
- **Auth**: JWT + bcrypt (access/refresh tokens)
- **Estado**: TanStack Query (React Query) + Zustand
- **Formularios**: React Hook Form + Zod
- **UI**: Headless UI / Radix UI + Lucide Icons
- **Gráficos**: Recharts / Chart.js
- **Testing**: Vitest + Playwright

---

## Estructura de Carpetas

```
weaita/
├── .github/
│   └── workflows/
│       ├── ci.yml              # CI/CD pipeline
│       └── deploy.yml          # Deploy automático
├── docker/
│   ├── docker-compose.yml      # Orquestación local
│   ├── docker-compose.prod.yml # Producción
│   ├── Dockerfile.frontend
│   ├── Dockerfile.backend
│   └── nginx.conf              # Reverse proxy
├── docs/
│   ├── api.md                  # Documentación API (OpenAPI/Swagger)
│   ├── database.md             # Esquema ER, migraciones
│   ├── deployment.md           # Guía deploy
│   └── development.md          # Setup local, convenciones
├── frontend/                   # React + Vite + TS
│   ├── public/
│   │   ├── favicon.ico
│   │   ├── manifest.json
│   │   └── robots.txt
│   ├── src/
│   │   ├── app/
│   │   │   ├── providers.tsx       # QueryClient, Auth, Theme providers
│   │   │   ├── routes.tsx          # Configuración de rutas (React Router)
│   │   │   └── layout/
│   │   │       ├── MainLayout.tsx  # Layout principal con sidebar/header
│   │   │       ├── AuthLayout.tsx  # Layout para login/register
│   │   │       ├── Sidebar.tsx     # Navegación lateral
│   │   │       ├── Header.tsx      # Barra superior (user, notificaciones)
│   │   │       └── Breadcrumbs.tsx
│   │   ├── features/               # Feature-based architecture
│   │   │   ├── auth/
│   │   │   │   ├── api/
│   │   │   │   │   ├── authApi.ts      # Endpoints: login, register, refresh, me
│   │   │   │   │   └── types.ts        # Tipos: User, LoginRequest, TokenResponse
│   │   │   │   ├── components/
│   │   │   │   │   ├── LoginForm.tsx
│   │   │   │   │   ├── RegisterForm.tsx
│   │   │   │   │   ├── ForgotPasswordForm.tsx
│   │   │   │   │   └── ProtectedRoute.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   ├── useAuth.ts
│   │   │   │   │   └── usePermissions.ts
│   │   │   │   ├── store/
│   │   │   │   │   └── authStore.ts    # Zustand: user, tokens, permissions
│   │   │   │   ├── pages/
│   │   │   │   │   ├── LoginPage.tsx
│   │   │   │   │   ├── RegisterPage.tsx
│   │   │   │   │   └── ForgotPasswordPage.tsx
│   │   │   │   ├── schemas/
│   │   │   │   │   └── authSchemas.ts  # Zod schemas validación
│   │   │   │   └── index.ts
│   │   │   ├── products/
│   │   │   │   ├── api/
│   │   │   │   │   ├── productsApi.ts    # CRUD productos, categorías, stock
│   │   │   │   │   └── types.ts          # Product, Category, StockMovement, ProductFilters
│   │   │   │   ├── components/
│   │   │   │   │   ├── ProductTable.tsx
│   │   │   │   │   ├── ProductForm.tsx   # Modal crear/editar
│   │   │   │   │   ├── ProductCard.tsx   # Vista grid
│   │   │   │   │   ├── CategorySelect.tsx
│   │   │   │   │   ├── StockIndicator.tsx
│   │   │   │   │   ├── BarcodeInput.tsx
│   │   │   │   │   └── ImageUpload.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   ├── useProducts.ts
│   │   │   │   │   ├── useCategories.ts
│   │   │   │   │   └── useStock.ts
│   │   │   │   ├── store/
│   │   │   │   │   └── productsStore.ts  # Filtros, paginación, selección
│   │   │   │   ├── pages/
│   │   │   │   │   ├── ProductsListPage.tsx
│   │   │   │   │   ├── ProductDetailPage.tsx
│   │   │   │   │   ├── CategoriesPage.tsx
│   │   │   │   │   └── StockMovementsPage.tsx
│   │   │   │   ├── schemas/
│   │   │   │   │   └── productSchemas.ts
│   │   │   │   └── index.ts
│   │   │   ├── sales/
│   │   │   │   ├── api/
│   │   │   │   │   ├── salesApi.ts         # POS, ventas, tickets, pagos
│   │   │   │   │   └── types.ts            # Sale, SaleItem, Payment, Cart, Ticket
│   │   │   │   ├── components/
│   │   │   │   │   ├── PosScreen.tsx       # Pantalla principal POS
│   │   │   │   │   ├── CartSidebar.tsx     # Carrito lateral
│   │   │   │   │   ├── ProductSearch.tsx   # Buscador productos (código/barra)
│   │   │   │   │   ├── PaymentModal.tsx    # Modal pagos (efectivo, tarjeta, mixto)
│   │   │   │   │   ├── TicketPreview.tsx   # Vista previa ticket
│   │   │   │   │   ├── TicketPrinter.tsx   # Impresión térmica (ESC/POS)
│   │   │   │   │   ├── ClientSelector.tsx  # Seleccionar/cliente walk-in
│   │   │   │   │   ├── DiscountInput.tsx
│   │   │   │   │   └── SaleHistoryTable.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   ├── useCart.ts          # Estado carrito (Zustand)
│   │   │   │   │   ├── usePos.ts           # Lógica POS
│   │   │   │   │   └── useSales.ts
│   │   │   │   ├── store/
│   │   │   │   │   └── cartStore.ts        # Carrito persistente (localStorage)
│   │   │   │   ├── pages/
│   │   │   │   │   ├── PosPage.tsx
│   │   │   │   │   ├── SalesHistoryPage.tsx
│   │   │   │   │   ├── SaleDetailPage.tsx
│   │   │   │   │   └── ReturnsPage.tsx     # Devoluciones
│   │   │   │   ├── schemas/
│   │   │   │   │   └── saleSchemas.ts
│   │   │   │   └── index.ts
│   │   │   ├── purchases/
│   │   │   │   ├── api/
│   │   │   │   │   ├── purchasesApi.ts     # Órdenes compra, recepción, proveedores
│   │   │   │   │   └── types.ts            # PurchaseOrder, Supplier, PurchaseItem
│   │   │   │   ├── components/
│   │   │   │   │   ├── PurchaseOrderForm.tsx
│   │   │   │   │   ├── SupplierTable.tsx
│   │   │   │   │   ├── SupplierForm.tsx
│   │   │   │   │   ├── ReceiveItemsModal.tsx
│   │   │   │   │   └── PurchaseHistoryTable.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   ├── useSuppliers.ts
│   │   │   │   │   └── usePurchases.ts
│   │   │   │   ├── pages/
│   │   │   │   │   ├── SuppliersPage.tsx
│   │   │   │   │   ├── PurchaseOrdersPage.tsx
│   │   │   │   │   ├── ReceivePurchasePage.tsx
│   │   │   │   │   └── PurchaseDetailPage.tsx
│   │   │   │   └── index.ts
│   │   │   ├── reports/
│   │   │   │   ├── api/
│   │   │   │   │   ├── reportsApi.ts       # Endpoints reportes
│   │   │   │   │   └── types.ts            # ReportFilters, SalesReport, StockReport, ProfitReport
│   │   │   │   ├── components/
│   │   │   │   │   ├── DashboardCards.tsx  # KPIs principales
│   │   │   │   │   ├── SalesChart.tsx      # Gráfico ventas (Recharts)
│   │   │   │   │   ├── TopProductsChart.tsx
│   │   │   │   │   ├── StockAlertChart.tsx
│   │   │   │   │   ├── ProfitMarginChart.tsx
│   │   │   │   │   ├── DateRangePicker.tsx
│   │   │   │   │   ├── ExportButtons.tsx   # PDF, Excel, CSV
│   │   │   │   │   └── ReportTable.tsx     # Tabla genérica con orden/filtrado
│   │   │   │   ├── hooks/
│   │   │   │   │   ├── useSalesReport.ts
│   │   │   │   │   ├── useStockReport.ts
│   │   │   │   │   └── useProfitReport.ts
│   │   │   │   ├── pages/
│   │   │   │   │   ├── DashboardPage.tsx
│   │   │   │   │   ├── SalesReportPage.tsx
│   │   │   │   │   ├── StockReportPage.tsx
│   │   │   │   │   ├── ProfitReportPage.tsx
│   │   │   │   │   └── CustomReportPage.tsx
│   │   │   │   └── index.ts
│   │   │   ├── users/
│   │   │   │   ├── api/
│   │   │   │   │   ├── usersApi.ts
│   │   │   │   │   └── types.ts            # User, Role, Permission
│   │   │   │   ├── components/
│   │   │   │   │   ├── UserTable.tsx
│   │   │   │   │   ├── UserForm.tsx
│   │   │   │   │   ├── RoleBadge.tsx
│   │   │   │   │   └── PermissionMatrix.tsx
│   │   │   │   ├── hooks/
│   │   │   │   │   └── useUsers.ts
│   │   │   │   ├── pages/
│   │   │   │   │   ├── UsersPage.tsx
│   │   │   │   │   ├── RolesPage.tsx
│   │   │   │   │   └── ProfilePage.tsx
│   │   │   │   └── index.ts
│   │   │   └── settings/
│   │   │       ├── api/
│   │   │       ├── components/
│   │   │       │   ├── CompanyInfoForm.tsx
│   │   │       │   ├── TaxSettingsForm.tsx
│   │   │       │   ├── PosSettingsForm.tsx
│   │   │       │   └── PrinterSettingsForm.tsx
│   │   │       ├── pages/
│   │   │       │   └── SettingsPage.tsx
│   │   │       └── index.ts
│   │   ├── shared/
│   │   │   ├── components/
│   │   │   │   ├── ui/                     # Componentes base reutilizables
│   │   │   │   │   ├── Button.tsx
│   │   │   │   │   ├── Input.tsx
│   │   │   │   │   ├── Select.tsx
│   │   │   │   │   ├── Modal.tsx
│   │   │   │   │   ├── Table.tsx
│   │   │   │   │   ├── Pagination.tsx
│   │   │   │   │   ├── Badge.tsx
│   │   │   │   │   ├── Alert.tsx
│   │   │   │   │   ├── Loader.tsx
│   │   │   │   │   ├── Tooltip.tsx
│   │   │   │   │   ├── Dropdown.tsx
│   │   │   │   │   ├── Tabs.tsx
│   │   │   │   │   ├── Avatar.tsx
│   │   │   │   │   └── index.ts
│   │   │   │   ├── forms/                  # Componentes form avanzados
│   │   │   │   │   ├── FormField.tsx
│   │   │   │   │   ├── FormArray.tsx
│   │   │   │   │   ├── DatePicker.tsx
│   │   │   │   │   ├── FileUpload.tsx
│   │   │   │   │   └── RichTextEditor.tsx
│   │   │   │   ├── layout/
│   │   │   │   │   ├── Container.tsx
│   │   │   │   │   ├── Grid.tsx
│   │   │   │   │   ├── Flex.tsx
│   │   │   │   │   └── Section.tsx
│   │   │   │   └── feedback/
│   │   │   │       ├── Toast.tsx
│   │   │   │       ├── ConfirmDialog.tsx
│   │   │   │       └── EmptyState.tsx
│   │   │   ├── hooks/
│   │   │   │   ├── useDebounce.ts
│   │   │   │   ├── useLocalStorage.ts
│   │   │   │   ├── useMediaQuery.ts
│   │   │   │   ├── useClickOutside.ts
│   │   │   │   ├── useKeyboard.ts
│   │   │   │   └── useInterval.ts
│   │   │   ├── utils/
│   │   │   │   ├── format.ts               # formatCurrency, formatDate, formatNumber
│   │   │   │   ├── validation.ts           # helpers Zod
│   │   │   │   ├── constants.ts            # enums, constantes app
│   │   │   │   ├── permissions.ts          # checkPermission, hasRole
│   │   │   │   ├── storage.ts              # localStorage helpers
│   │   │   │   ├── export.ts               # exportToCSV, exportToExcel, printToPDF
│   │   │   │   └── helpers.ts              # classNames, clamp, debounce, etc.
│   │   │   ├── styles/
│   │   │   │   ├── globals.css             # Tailwind base + custom properties
│   │   │   │   ├── variables.css           # CSS custom properties (tema)
│   │   │   │   └── animations.css          # Keyframes, transitions
│   │   │   └── types/
│   │   │       ├── api.ts                  # ApiResponse, PaginatedResponse, ApiError
│   │   │       ├── common.ts               # ID, Timestamp, UUID, etc.
│   │   │       └── env.d.ts                # Variables de entorno Vite
│   │   ├── config/
│   │   │   ├── api.ts                      # Axios instance, interceptors
│   │   │   ├── queryClient.ts              # TanStack Query config
│   │   │   ├── theme.ts                    # Config tema (light/dark)
│   │   │   └── routes.ts                   # Rutas constantes
│   │   ├── main.tsx                        # Entry point
│   │   ├── App.tsx                         # Root component
│   │   └── vite-env.d.ts
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   ├── postcss.config.js
│   ├── .eslintrc.cjs
│   ├── .prettierrc
│   └── .env.example
├── backend/                    # FastAPI + SQLAlchemy + Alembic
│   ├── app/
│   │   ├── main.py                    # Entry point FastAPI
│   │   ├── core/
│   │   │   ├── config.py              # Settings (Pydantic Settings)
│   │   │   ├── security.py            # JWT, password hashing, OAuth2
│   │   │   ├── database.py            # Engine, session, Base
│   │   │   ├── exceptions.py          # Custom exceptions, handlers
│   │   │   ├── middleware.py          # CORS, logging, rate limiting
│   │   │   └── constants.py           # Enums, constantes compartidas
│   │   ├── models/                    # SQLAlchemy Models
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # BaseModel, TimestampMixin, UUIDMixin
│   │   │   ├── user.py                # User, Role, Permission, UserRole
│   │   │   ├── product.py             # Product, Category, ProductImage, StockMovement
│   │   │   ├── sale.py                # Sale, SaleItem, Payment, Ticket, Return
│   │   │   ├── purchase.py            # Supplier, PurchaseOrder, PurchaseItem, PurchaseReceipt
│   │   │   └── settings.py            # CompanySettings, TaxConfig, PosConfig, PrinterConfig
│   │   ├── schemas/                   # Pydantic Schemas (Request/Response)
│   │   │   ├── __init__.py
│   │   │   ├── common.py              # BaseSchema, PaginatedResponse, Message
│   │   │   ├── auth.py                # Login, Register, Token, Refresh, PasswordReset
│   │   │   ├── user.py                # UserCreate, UserUpdate, UserResponse, RoleResponse
│   │   │   ├── product.py             # ProductCreate, ProductUpdate, ProductResponse, CategorySchema
│   │   │   ├── sale.py                # SaleCreate, SaleResponse, CartItem, PaymentSchema, TicketSchema
│   │   │   ├── purchase.py            # SupplierCreate, PurchaseOrderCreate, ReceiveItems
│   │   │   ├── report.py              # ReportFilters, SalesReport, StockReport, ProfitReport
│   │   │   └── settings.py            # CompanySettingsSchema, TaxSchema
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                # Dependencias: get_db, get_current_user, permissions
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py          # APIRouter principal v1
│   │   │   │   ├── auth.py            # POST /login, /register, /refresh, /me, /logout
│   │   │   │   ├── users.py           # CRUD users, roles, permissions
│   │   │   │   ├── products.py        # CRUD products, categories, stock movements
│   │   │   │   ├── sales.py           # POS, sales history, returns, tickets
│   │   │   │   ├── purchases.py       # Suppliers, purchase orders, receiving
│   │   │   │   ├── reports.py         # Dashboard, sales, stock, profit reports
│   │   │   │   └── settings.py        # Company, tax, POS, printer settings
│   │   │   └── health.py              # Health check endpoint
│   │   ├── services/                  # Lógica de negocio
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py        # Login, register, tokens, password reset
│   │   │   ├── user_service.py        # Users, roles, permissions
│   │   │   ├── product_service.py     # Products, categories, stock logic
│   │   │   ├── sale_service.py        # POS logic, payments, tickets, returns
│   │   │   ├── purchase_service.py    # Suppliers, POs, receiving, stock update
│   │   │   ├── report_service.py      # Aggregations, calculations, exports
│   │   │   ├── stock_service.py       # Stock movements, alerts, valuation
│   │   │   ├── ticket_service.py      # Generación tickets (PDF, thermal ESC/POS)
│   │   │   ├── email_service.py       # Notificaciones, password reset
│   │   │   └── export_service.py      # Excel, CSV, PDF generation
│   │   ├── repositories/              # Data access layer (opcional, patron Repository)
│   │   │   ├── __init__.py
│   │   │   ├── base_repository.py
│   │   │   ├── user_repository.py
│   │   │   ├── product_repository.py
│   │   │   ├── sale_repository.py
│   │   │   └── purchase_repository.py
│   │   ├── tasks/                     # Background tasks (Celery/RQ)
│   │   │   ├── __init__.py
│   │   │   ├── celery_app.py
│   │   │   ├── email_tasks.py
│   │   │   ├── report_tasks.py        # Generación reportes programados
│   │   │   └── stock_alert_tasks.py   # Alertas stock bajo
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── formatting.py          # format_currency, format_date
│   │       ├── validation.py          # Validators custom
│   │       ├── permissions.py         # Permission checking
│   │       └── pagination.py          # Pagination helpers
│   ├── alembic/
│   │   ├── versions/                  # Migraciones automáticas
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── alembic.ini
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                # Fixtures pytest
│   │   ├── unit/
│   │   │   ├── test_auth.py
│   │   │   ├── test_products.py
│   │   │   ├── test_sales.py
│   │   │   └── test_reports.py
│   │   ├── integration/
│   │   │   ├── test_api_auth.py
│   │   │   ├── test_api_products.py
│   │   │   └── test_api_sales.py
│   │   └── fixtures/
│   │       ├── users.json
│   │       ├── products.json
│   │       └── sales.json
│   ├── scripts/
│   │   ├── seed.py                    # Datos iniciales (roles, admin, config)
│   │   ├── create_admin.py
│   │   └── backup_db.py
│   ├── requirements/
│   │   ├── base.txt
│   │   ├── development.txt
│   │   ├── production.txt
│   │   └── testing.txt
│   ├── pyproject.toml                 # Configuración proyecto (ruff, mypy, pytest)
│   ├── .env.example
│   ├── .env.development
│   ├── .env.production
│   ├── Dockerfile
│   └── README.md
├── .gitignore
├── .env.example                      # Variables de entorno raíz
├── README.md
├── docker-compose.yml
├── docker-compose.prod.yml
├── Makefile                          # Comandos útiles (dev, test, build, deploy)
└── LICENSE
```

---

## Esquema de Base de Datos (Principales Tablas)

```sql
-- Usuarios y Autenticación
users (
    id UUID PK,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    phone VARCHAR(50),
    avatar_url VARCHAR(500),
    is_active BOOLEAN DEFAULT true,
    is_superuser BOOLEAN DEFAULT false,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

roles (
    id UUID PK,
    name VARCHAR(100) UNIQUE NOT NULL,      -- admin, manager, cashier, viewer
    description TEXT,
    created_at TIMESTAMP DEFAULT NOW()
)

permissions (
    id UUID PK,
    name VARCHAR(100) UNIQUE NOT NULL,      -- products:read, products:write, sales:create, etc.
    description TEXT
)

user_roles (user_id, role_id)              -- Many-to-Many
role_permissions (role_id, permission_id)  -- Many-to-Many

-- Productos e Inventario
categories (
    id UUID PK,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    parent_id UUID REFERENCES categories(id), -- Subcategorías
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW()
)

products (
    id UUID PK,
    sku VARCHAR(100) UNIQUE NOT NULL,
    barcode VARCHAR(100) UNIQUE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category_id UUID REFERENCES categories(id),
    cost_price DECIMAL(12,4) NOT NULL,      -- Precio costo
    sale_price DECIMAL(12,4) NOT NULL,      -- Precio venta
    tax_rate DECIMAL(5,2) DEFAULT 0,        -- IVA % (ej: 21.00)
    stock_quantity INT DEFAULT 0,
    min_stock_level INT DEFAULT 0,          -- Alerta stock bajo
    max_stock_level INT,                    -- Opcional
    unit VARCHAR(50) DEFAULT 'unidad',      -- unidad, kg, litro, metro
    track_stock BOOLEAN DEFAULT true,
    is_active BOOLEAN DEFAULT true,
    image_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

product_images (
    id UUID PK,
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    url VARCHAR(500) NOT NULL,
    alt_text VARCHAR(255),
    is_primary BOOLEAN DEFAULT false,
    sort_order INT DEFAULT 0
)

stock_movements (
    id UUID PK,
    product_id UUID REFERENCES products(id),
    type VARCHAR(20) NOT NULL,              -- IN, OUT, ADJUSTMENT, TRANSFER, RETURN
    quantity INT NOT NULL,
    reference_type VARCHAR(50),             -- sale, purchase, adjustment, return
    reference_id UUID,                      -- ID de la venta, compra, etc.
    user_id UUID REFERENCES users(id),
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW()
)

-- Ventas
sales (
    id UUID PK,
    sale_number VARCHAR(50) UNIQUE NOT NULL, -- Formato: V-2024-000001
    client_id UUID REFERENCES clients(id),   -- NULL = consumidor final
    user_id UUID REFERENCES users(id),       -- Vendedor
    subtotal DECIMAL(12,4) NOT NULL,
    tax_amount DECIMAL(12,4) DEFAULT 0,
    discount_amount DECIMAL(12,4) DEFAULT 0,
    total DECIMAL(12,4) NOT NULL,
    payment_status VARCHAR(20) DEFAULT 'pending', -- pending, paid, partial, refunded
    sale_status VARCHAR(20) DEFAULT 'completed',  -- completed, cancelled, returned
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

sale_items (
    id UUID PK,
    sale_id UUID REFERENCES sales(id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(id),
    product_name VARCHAR(255) NOT NULL,      -- Snapshot nombre
    product_sku VARCHAR(100),
    unit_price DECIMAL(12,4) NOT NULL,       -- Precio al momento
    quantity INT NOT NULL,
    discount DECIMAL(12,4) DEFAULT 0,
    tax_rate DECIMAL(5,2) DEFAULT 0,
    line_total DECIMAL(12,4) NOT NULL
)

payments (
    id UUID PK,
    sale_id UUID REFERENCES sales(id) ON DELETE CASCADE,
    method VARCHAR(20) NOT NULL,             -- cash, card, transfer, check, mixed
    amount DECIMAL(12,4) NOT NULL,
    reference VARCHAR(100),                  -- Número transacción, cheque, etc.
    received_amount DECIMAL(12,4),           -- Para efectivo: monto recibido
    change_amount DECIMAL(12,4),             -- Para efectivo: vuelto
    status VARCHAR(20) DEFAULT 'completed',  -- completed, failed, refunded
    processed_at TIMESTAMP DEFAULT NOW()
)

tickets (
    id UUID PK,
    sale_id UUID REFERENCES sales(id) UNIQUE,
    ticket_number VARCHAR(50) UNIQUE NOT NULL,
    content_json JSONB,                      -- Datos completos para reimpresión
    printed_at TIMESTAMP,
    printer_name VARCHAR(100)
)

returns (
    id UUID PK,
    sale_id UUID REFERENCES sales(id),
    user_id UUID REFERENCES users(id),
    reason VARCHAR(255),
    status VARCHAR(20) DEFAULT 'pending',    -- pending, approved, rejected, completed
    refund_amount DECIMAL(12,4),
    created_at TIMESTAMP DEFAULT NOW()
)

return_items (
    id UUID PK,
    return_id UUID REFERENCES returns(id) ON DELETE CASCADE,
    sale_item_id UUID REFERENCES sale_items(id),
    quantity INT NOT NULL,
    refund_amount DECIMAL(12,4)
)

-- Clientes
clients (
    id UUID PK,
    document_type VARCHAR(20),               -- DNI, CUIT, RUC, Pasaporte
    document_number VARCHAR(50) UNIQUE,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255),
    phone VARCHAR(50),
    address TEXT,
    city VARCHAR(100),
    state VARCHAR(100),
    postal_code VARCHAR(20),
    country VARCHAR(100) DEFAULT 'Argentina',
    tax_condition VARCHAR(50),               -- Responsable Inscripto, Monotributo, Consumidor Final
    credit_limit DECIMAL(12,2) DEFAULT 0,
    current_balance DECIMAL(12,2) DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

-- Compras / Proveedores
suppliers (
    id UUID PK,
    name VARCHAR(255) NOT NULL,
    contact_person VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    address TEXT,
    city VARCHAR(100),
    tax_id VARCHAR(50),                      -- CUIT/RUC
    payment_terms VARCHAR(100),              -- 30 días, contado, etc.
    is_active BOOLEAN DEFAULT true,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

purchase_orders (
    id UUID PK,
    order_number VARCHAR(50) UNIQUE NOT NULL, -- OC-2024-000001
    supplier_id UUID REFERENCES suppliers(id),
    user_id UUID REFERENCES users(id),        -- Quien crea la orden
    status VARCHAR(20) DEFAULT 'draft',       -- draft, sent, confirmed, partial, received, cancelled
    subtotal DECIMAL(12,4) DEFAULT 0,
    tax_amount DECIMAL(12,4) DEFAULT 0,
    total DECIMAL(12,4) DEFAULT 0,
    expected_date DATE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
)

purchase_order_items (
    id UUID PK,
    purchase_order_id UUID REFERENCES purchase_orders(id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(id),
    product_name VARCHAR(255) NOT NULL,
    unit_cost DECIMAL(12,4) NOT NULL,
    quantity_ordered INT NOT NULL,
    quantity_received INT DEFAULT 0,
    tax_rate DECIMAL(5,2) DEFAULT 0,
    line_total DECIMAL(12,4) NOT NULL
)

purchase_receipts (
    id UUID PK,
    purchase_order_id UUID REFERENCES purchase_orders(id),
    user_id UUID REFERENCES users(id),
    receipt_number VARCHAR(50) UNIQUE NOT NULL,
    received_date TIMESTAMP DEFAULT NOW(),
    notes TEXT
)

purchase_receipt_items (
    id UUID PK,
    purchase_receipt_id UUID REFERENCES purchase_receipts(id) ON DELETE CASCADE,
    purchase_order_item_id UUID REFERENCES purchase_order_items(id),
    quantity_received INT NOT NULL,
    unit_cost DECIMAL(12,4) NOT NULL        -- Costo real al recibir
)

-- Configuración
company_settings (
    id UUID PK DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    trade_name VARCHAR(255),
    tax_id VARCHAR(50),                      -- CUIT
    address TEXT,
    phone VARCHAR(50),
    email VARCHAR(255),
    website VARCHAR(255),
    logo_url VARCHAR(500),
    default_tax_rate DECIMAL(5,2) DEFAULT 21.00,
    currency VARCHAR(3) DEFAULT 'ARS',
    timezone VARCHAR(50) DEFAULT 'America/Argentina/Buenos_Aires',
    invoice_prefix VARCHAR(20) DEFAULT 'V',
    purchase_prefix VARCHAR(20) DEFAULT 'OC',
    updated_at TIMESTAMP DEFAULT NOW()
)

tax_configs (
    id UUID PK,
    name VARCHAR(100) NOT NULL,              -- IVA 21%, IVA 10.5%, Exento
    rate DECIMAL(5,2) NOT NULL,
    description TEXT,
    is_default BOOLEAN DEFAULT false,
    is_active BOOLEAN DEFAULT true
)

pos_configs (
    id UUID PK DEFAULT gen_random_uuid(),
    auto_print_ticket BOOLEAN DEFAULT true,
    default_payment_method VARCHAR(20) DEFAULT 'cash',
    allow_discount BOOLEAN DEFAULT true,
    max_discount_percent DECIMAL(5,2) DEFAULT 100,
    require_client BOOLEAN DEFAULT false,
    quick_products_enabled BOOLEAN DEFAULT true,
    updated_at TIMESTAMP DEFAULT NOW()
)

printer_configs (
    id UUID PK,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL,               -- thermal, a4, pdf
    connection_type VARCHAR(20),             -- usb, network, bluetooth
    ip_address VARCHAR(50),
    port INT,
    paper_width INT DEFAULT 80,              -- mm
    is_default BOOLEAN DEFAULT false,
    is_active BOOLEAN DEFAULT true
)
```

---

## Flujo de Datos Clave

### 1. **Login & Auth**
```
Frontend (LoginForm) → POST /api/v1/auth/login → Backend (auth_service)
    → Verify credentials → Generate JWT (access + refresh) → Set HttpOnly cookies
    → Return user + permissions → Frontend (authStore) → Redirect to Dashboard
```

### 2. **POS - Venta Rápida**
```
PosScreen → useCart (Zustand) → Add products (scan/barcode/search)
    → CartSidebar shows items → PaymentModal (cash/card/mixed)
    → POST /api/v1/sales → sale_service.create_sale()
        → Validate stock → Create Sale + SaleItems + Payments
        → Update product stock (stock_movements OUT)
        → Generate ticket (ticket_service) → Print (ESC/POS)
        → Return sale + ticket → Frontend shows TicketPreview → Auto-print
```

### 3. **Compra - Recepción Mercancía**
```
ReceivePurchasePage → POST /api/v1/purchases/{id}/receive
    → purchase_service.receive_items()
        → Create PurchaseReceipt + ReceiptItems
        → Update product stock (stock_movements IN)
        → Update PO status (partial/received)
        → Update product cost_price (promedio ponderado opcional)
```

### 4. **Reportes - Dashboard**
```
DashboardPage → Parallel queries:
    - useSalesReport({period: 'today'}) → GET /reports/sales
    - useStockReport({alert: true}) → GET /reports/stock/alerts
    - useProfitReport({period: 'month'}) → GET /reports/profit
    → Render DashboardCards + Charts (Recharts)
```

---

## Variables de Entorno

### Frontend (`.env`)
```env
VITE_API_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws
VITE_APP_NAME=Weaita POS
VITE_DEFAULT_CURRENCY=ARS
VITE_DATE_FORMAT=DD/MM/YYYY
VITE_ENABLE_DEVTOOLS=true
```

### Backend (`.env`)
```env
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/weaita
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Security
SECRET_KEY=your-super-secret-key-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
BCRYPT_ROUNDS=12

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# Email (opcional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=noreply@weaita.com

# Redis (para Celery/cache)
REDIS_URL=redis://localhost:6379/0

# App
ENVIRONMENT=development
LOG_LEVEL=INFO
```

---

## Comandos de Desarrollo (Makefile)

```makefile
# Desarrollo
dev:                    # Levantar todo con docker-compose
dev-frontend:           # Solo frontend (Vite dev server)
dev-backend:            # Solo backend (uvicorn reload)
dev-db:                 # Solo PostgreSQL

# Base de datos
db-migrate:             # Ejecutar migraciones Alembic
db-migrate-create:      # Crear nueva migración (make db-migrate-create MSG="add field")
db-seed:                # Poblar datos iniciales
db-reset:               # Drop + create + migrate + seed
db-backup:              # Backup PostgreSQL
db-restore:             # Restore desde backup

# Testing
test:                   # Todos los tests (frontend + backend)
test-frontend:          # Vitest + Playwright
test-backend:           # Pytest
test-coverage:          # Con cobertura

# Calidad código
lint:                   # Ruff + ESLint
format:                 # Ruff format + Prettier
type-check:             # mypy + tsc --noEmit

# Build
build:                  # Build frontend + backend Docker images
build-frontend:
build-backend:

# Deploy
deploy-staging:
deploy-prod:

# Utilidades
logs:                   # Ver logs docker-compose
shell-backend:          # Shell en contenedor backend
shell-db:               # psql en contenedor DB
```

---

## Próximos Pasos Recomendados

1. **Inicializar repositorio** con esta estructura
2. **Configurar Docker Compose** para desarrollo local (PostgreSQL + Redis + Backend + Frontend)
3. **Implementar Auth** (backend: JWT, frontend: login + protected routes)
4. **CRUD Productos** (backend + frontend completo)
5. **POS Básico** (carrito + pago efectivo + ticket)
6. **Compras/Proveedores** (órdenes + recepción)
7. **Reportes** (dashboard + gráficos)
8. **Usuarios/Roles** (admin panel)
9. **Configuraciones** (empresa, impuestos, impresoras)
10. **Testing + CI/CD** + Deploy

---

## Notas de Implementación

- **Autenticación**: JWT en HttpOnly cookies (access) + localStorage (refresh) para seguridad
- **Permisos**: RBAC basado en roles/permisos, validado en backend (dependencies) y frontend (ProtectedRoute)
- **Stock**: Movimientos inmutables (auditoría), stock actual calculado o cached en products.stock_quantity
- **Precios**: Guardar snapshot en sale_items/purchase_order_items (historial inmutable)
- **Tickets**: Generar PDF para A4 + ESC/POS raw para térmicas (librería `escpos` Python / `react-thermal-printer` frontend)
- **Moneda**: Usar `DECIMAL(12,4)` en BD, formatear en frontend según locale
- **Offline POS**: Persistir carrito en IndexedDB/localStorage, sincronizar al recuperar conexión
- **Impresión**: Web Bluetooth API / Web USB API para impresoras térmicas directas desde navegador