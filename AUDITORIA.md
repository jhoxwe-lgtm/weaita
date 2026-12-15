# Auditoría de Weaita POS

Fecha: 15 de diciembre de 2026

Esta auditoría explica cómo funciona el proyecto y qué está
realmente implementado. Se probó con los contenedores Docker
encendidos y con la API en vivo.

---

## 1. Qué es

Weaita POS es un sistema de punto de venta (caja y ventas)
para negocios pequeños y medianos.

Tiene dos partes:

- **Backend:** API hecha con Python (FastAPI). Guarda los datos en
  PostgreSQL (`weaita-db`), usa Redis (`weaita-redis`) y tiene dos
  procesos de Celery (worker y beat) para tareas en segundo plano.
- **Frontend:** página web hecha con React + TypeScript. Se sirve con
  Vite en el puerto 5173.

Todo corre con Docker Compose (6 contenedores en la red
`weaita-network`).

### Cómo se levanta

```bash
docker compose up -d
docker compose exec backend python scripts/seed.py
```

Direcciones:

- Frontend: <http://localhost:5173>
- Backend: <http://localhost:8000>
- Documentación de la API: <http://localhost:8000/docs>

Usuario de prueba (lo crea el seed):
`admin@weaita.com` / `Admin123!`

El seed crea 14 categorías, 25 productos y ese usuario administrador.
Se puede correr varias veces sin duplicar datos.

---

## 2. Backend: qué está implementado

El backend está bastante completo. Tiene, por área:

- **Usuarios y seguridad:** registro, login con JWT, roles y permisos,
  cambio de contraseña, recuperar contraseña. El envío de correo de
  recuperación **no** está hecho (hay un TODO en `auth.py`).
- **Productos:** categorías (con subcategorías), productos, precios,
  stock, movimientos de stock y alertas de stock bajo.
- **Ventas:** crear venta, anular, devoluciones, clientes, numeración
  de tickets.
- **Compras:** proveedores, órdenes de compra, recepción de mercadería,
  costo promedio.
- **Configuración:** empresa, impuestos, impresoras, caja/POS.
- **Reportes:** dashboard, ventas, stock y ganancias.
- **Tareas en segundo plano (Celery):** solo existe la tarea `ping`.
  No hay tareas reales ni horario (beat) configurado.
- **Respaldos:** script `scripts/backup_db.py` que usa `pg_dump`.

Los endpoints están dentro de `backend/app/api/v1/`.

### Datos de prueba y credenciales

Las credenciales de desarrollo están en el repo:
`weaita123`, `dev-secret-key-change-in-production-min-32-chars`
y `Admin123!`. Eso es normal en desarrollo, pero **no** se deben usar
en producción.

---

## 3. Backend: bugs encontrados en vivo

Estos fallos se vieron con la API encendida y el usuario admin
logueado.

| Endpoint | Qué pasa |
|---|---|
| `GET /products` y `GET /products/search` | Error 400: `MissingGreenlet` en `category.children`. La relación de categorías no se carga antes de responder. |
| `GET /reports/sales` | Error 500: `missing FROM-clause entry for table "products"`. Falla la consulta SQL. |
| `GET /reports/stock` | Error 500: `'str' object has no attribute 'value'` en `reports.py` línea 466. |
| `GET /reports/profit` | Error 500. Usa el costo actual del producto, así que la ganancia histórica no es exacta. |
| `GET /settings/pos` | Error 400: falla la validación de `PosConfigResponse`. |
| `GET /sales/returns` | Error 422. La ruta choca con `/sales/{sale_id}` y se toma `returns` como un número de venta. |

Otros riesgos de lógica:

- **Stock sin bloqueo:** al vender o recibir compras no se usa
  `with_for_update()`. Dos ventas al mismo tiempo pueden dejar el
  stock mal.
- **Numeración de ventas:** se calcula con `COUNT(*)+1`. Dos ventas
  simultáneas pueden repetir el mismo número.
- **Doble commit:** `create_sale` hace commit de la venta y luego
  otro del ticket. Si falla el segundo, la venta queda a medias.
- **Recepción de compras:** `accept_order` no valida que el dato no
  sea vacío (en `purchases.py`).
- **Rutas de clientes y proveedores:** son `/sales/clients` y
  `/purchases/suppliers`. No existen `/clients` ni `/suppliers`.

### Endpoints que sí responden bien (200)

Login, `reports/dashboard`, `sales`, `users/roles`,
`settings/company`, `settings/taxes`, `settings/printers`,
`products/categories`, `products/stock/movements`,
`purchases/orders`, `purchases/receipts` y `users`.

---

## 4. Frontend: qué está implementado

El frontend tiene 24 páginas definidas en las rutas, pero solo
**3 páginas son reales**:

- Iniciar sesión (`LoginPage`)
- Registro (`RegisterPage`)
- Recuperar contraseña (`ForgotPasswordPage`)

Las otras **21 páginas** usan el componente `ModulePlaceholder`,
que solo muestra un cartel con el nombre del módulo. No tienen
contenido ni conexión con la API.

El menú y las rutas protegidas funcionan. El chequeo de tipos
(`npm run type-check`) pasa. El lint no está configurado (no hay
`eslint.config.js`).

---

## 5. README contra lo que existe

El README promete cosas que **no** están implementadas:

- Envío de correos
- Impresión térmica ESC/POS
- Exportar PDF, Excel y CSV
- Gráficos con Recharts

El backend tiene la base para varias de estas funciones, pero el
frontend todavía no las usa ni las muestra.

---

## 6. Pruebas y calidad

- **No hay pruebas automáticas** en el proyecto (ni backend ni
  frontend).
- No hay CI configurado.
- El frontend compila y pasa el chequeo de tipos.
- La API se probó a mano contra los contenedores.

---

## 7. Veredicto

- **Backend:** está casi completo en funcionalidad, pero tiene bugs
  importantes en productos y reportes, y riesgos de stock y
  numeración.
- **Frontend:** está en etapa inicial. Solo sirve para entrar, salir
  y recuperar contraseña.
- **Producto:** es un **producto parcial**. Sirve como base y para
  pruebas técnicas, pero todavía no se puede usar en un negocio real
  para cobrar y controlar stock.

### Orden recomendado para arreglar

1. Corregir `GET /products` (cargar la relación de categorías).
2. Corregir los reportes (`sales`, `stock`, `profit`).
3. Corregir `settings/pos` y la ruta `sales/returns`.
4. Agregar bloqueo de stock (`with_for_update()`) y numeración
   segura de ventas.
5. Quitar el doble commit en `create_sale`.
6. Implementar las 21 páginas del frontend.
7. Agregar pruebas y tareas reales de Celery si se necesitan.

---

## 8. Riesgos para producción

- Credenciales de desarrollo incluidas en el repo.
- Sin bloqueo de concurrencia en stock y numeración.
- Sin pruebas automáticas ni CI.
- Funciones prometidas en el README sin implementar.

El repositorio de GitHub es privado. Se revisó antes de subir que no
hayan archivos `.env` reales ni secretos.
