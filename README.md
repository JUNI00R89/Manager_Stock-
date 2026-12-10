<div align="center">

# Manager Stock

**Inventario, ventas y operación para negocios pequeños en Colombia:**
tiendas, comidas, hoteles, servicios y bodegas, en un solo lugar.

[![CI](https://github.com/JUNI00R89/Manager_Stock-/actions/workflows/ci.yml/badge.svg)](https://github.com/JUNI00R89/Manager_Stock-/actions/workflows/ci.yml)
[![Versión](https://img.shields.io/github/v/release/JUNI00R89/Manager_Stock-?label=versi%C3%B3n)](https://github.com/JUNI00R89/Manager_Stock-/releases/latest)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-producci%C3%B3n-4169E1?logo=postgresql&logoColor=white)

[**Abrir la app**](https://manager-stock-oficial.onrender.com) ·
[**Descargar para Android**](https://github.com/JUNI00R89/Manager_Stock-/releases/latest) ·
[Documentación](docs/) ·
[Cambios](CHANGELOG.md)

<img src="docs/img/readme/panel.png" alt="Panel de control de Manager Stock con las ventas del día, el ticket promedio y la gráfica de ingresos de los últimos 7 días" width="900">

</div>

Proyecto formativo SENA – Tecnología en Análisis y Desarrollo de Software (ADSO).

**Estado:** versión 1.1.0 publicada, con la web en línea y la app de Android.
El repositorio se armó por etapas a partir de un prototipo; cada etapa entró
por rama y pull request ([`docs/plan-etapas.md`](docs/plan-etapas.md)). Los
cambios están en el [CHANGELOG](CHANGELOG.md) y lo que falta, en
[`docs/pendientes.md`](docs/pendientes.md).

> La app publicada corre en el plan gratuito de Render: si nadie la ha usado en
> un rato, la primera carga puede tardar cerca de un minuto.

**Contenido:** [Así se ve](#así-se-ve) · [Qué hace](#qué-hace) ·
[Tecnologías](#tecnologías) · [Ejecutar en Windows](#ejecutar-en-windows) ·
[Base de datos](#base-de-datos) · [Pruebas](#pruebas) · [API](#api) ·
[Despliegue](#despliegue) · [Documentación](#documentación) · [Autores](#autores)

## Así se ve

Una venta de principio a fin: buscar el producto, armar el carrito, cobrar en
efectivo y recibir el comprobante.

<p align="center">
  <img src="docs/img/readme/venta.gif" alt="Animación de una venta en el punto de venta: se busca café, se agregan cuatro productos al carrito, se cobra en efectivo y aparece el comprobante" width="900">
</p>

| | |
|---|---|
| <img src="docs/img/readme/punto-de-venta.png" alt="Punto de venta con la lista de productos, filtros por categoría y el carrito con cuatro productos"> | <img src="docs/img/readme/reportes.png" alt="Reportes y rentabilidad con ingresos, costo, utilidad y una gráfica de barras por día"> |
| **Punto de venta:** búsqueda, escáner, categorías y varios medios de pago. | **Reportes:** ingresos, costo de lo vendido y utilidad por periodo. |
| <img src="docs/img/readme/productos.png" alt="Catálogo de productos con valor del inventario, existencias y precios"> | <img src="docs/img/readme/bodega.png" alt="Resumen de bodega con valor al costo y a la venta, stock crítico y accesos a entradas, salidas y traslados"> |
| **Productos:** existencias, precios y valor del inventario. | **Bodega:** entradas, salidas, traslados, conteos y lotes. |
| <img src="docs/img/readme/hotel-disponibilidad.png" alt="Calendario de disponibilidad del hotel con las reservas por habitación"> | <img src="docs/img/readme/restaurante-catalogo.png" alt="Catálogo del restaurante con productos de venta, venta directa e ingredientes"> |
| **Hotel:** reservas por habitación en un calendario. | **Comidas:** carta, venta directa, recetas y cocina. |
| <img src="docs/img/readme/servicios-agenda.png" alt="Agenda semanal de citas por profesional"> | <img src="docs/img/readme/inicio.png" alt="Página de inicio pública de Manager Stock"> |
| **Servicios:** agenda de citas por profesional. | **Página de inicio** con planes y descargas. |

<p align="center">
  <img src="docs/img/readme/movil-panel.png" alt="Panel de control en un celular, con la barra de navegación inferior" width="260"><br>
  <em>En el celular, la misma web con navegación inferior.</em>
</p>

Las imágenes usan los negocios ficticios de
[`docs/USUARIOS_DE_PRUEBA.md`](docs/USUARIOS_DE_PRUEBA.md) con ventas generadas
por `scripts/seed_fake_sales_products.py`; no muestran datos reales.

## Qué hace

- **Cuentas y negocios:** registro con contraseña segura y aceptación de
  términos, sesión que se renueva con el uso, empleados con roles y permisos
  (también personalizados) y datos aislados entre negocios.
- **Planes:** Emprendedor, Negocio y Empresarial con cobro mensual por
  Mercado Pago; un mes gratis en Emprendedor. Sin plan vigente, el negocio
  queda en solo lectura ([ADR-007](docs/adr/ADR-007-sin-plan-gratis-con-prueba.md)).
- **Catálogo e inventario:** productos con foto, SKU automático, código de
  barras y escáner con la cámara, importación desde Excel, entradas, salidas,
  ajustes, mermas, traslados, conteos, lotes y vencimientos, ubicaciones,
  proveedores y órdenes de compra.
- **Ventas y caja:** punto de venta con varios medios de pago (efectivo,
  tarjeta, Nequi, Daviplata, Bre-B), fiado con cupo y abonos, devoluciones,
  turnos de caja, reportes y alertas.
- **Por tipo de negocio:**
  - **Comidas:** mesas, pedidos con adicionales, tablero de cocina, carta y
    recetas con costeo.
  - **Hotel:** llegadas y salidas del día, calendario de reservas, cuenta del
    huésped con consumos, abonos, limpieza e ingresos.
  - **Servicios:** profesionales con horario, agenda de citas y cobro de la cita.
  - **Bodega:** recepción de órdenes, traslados entre ubicaciones y conteos
    revisados.
- **Sin internet:** la web abre con los últimos datos guardados y las
  operaciones se envían al volver la conexión, sin duplicarse. La app web se
  puede instalar ([ADR-006](docs/adr/ADR-006-web-principal-y-android.md)).
- **Android:** la misma web como app (`android/`, Capacitor) y una app aparte
  que convierte el celular en lector de códigos por Bluetooth
  (`lector-bluetooth/`). Los APK se publican en los releases de GitHub.
- **Plataforma:** administración global para el SUPERADMIN (negocios,
  suscripciones, usuarios, soporte y auditoría).

## Tecnologías

| Parte | Tecnología |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, React Router |
| Backend | Python, FastAPI, Pydantic |
| Base de datos | SQLite en desarrollo y pruebas; PostgreSQL en producción ([ADR-005](docs/adr/ADR-005-postgresql-en-produccion.md)) |
| Pagos | Mercado Pago (suscripciones y Checkout Bricks) |
| Pruebas | pytest, Vitest, Testing Library; CI en GitHub Actions |

## Requisitos

- Python 3.11 o superior (la CI usa 3.13). En Windows, con el lanzador `py`.
- Node.js LTS (la CI usa 24) y npm.
- Internet la primera vez, para descargar las dependencias.

## Ejecutar en Windows

1. Doble clic en `INICIAR_MANAGER_STOCK.bat`. La primera vez crea `.venv` e
   instala las dependencias; luego abre dos terminales (API y web).
2. Abre <http://127.0.0.1:5173/>. La API queda en <http://127.0.0.1:8000>
   (salud en `/api/health`, documentación en `/docs`).

| Lanzador | Qué hace |
|---|---|
| `INICIAR_MANAGER_STOCK.bat` | Prepara el entorno e inicia la API y la web |
| `INICIAR_MANAGER_STOCK_LAN.bat` | Igual, abierto a celulares de la misma red Wi-Fi (`MANAGER_STOCK_ALLOW_LAN=1`) |
| `PREPARAR_BACKEND.bat` | Crea `.venv` e instala o repara las dependencias del backend |
| `CREAR_SUPERADMIN.bat` | Crea la cuenta de plataforma; la contraseña se pide oculta |
| `CREAR_DATOS_DE_PRUEBA.bat` | Carga cinco negocios ficticios con plan Empresarial; bloqueado en producción |

En Linux o macOS están `iniciar_manager_stock.sh` (con `LAN=1` para la red
local), `preparar_backend.sh`, `crear_superadmin.sh` y `crear_datos_de_prueba.sh`.

### Inicio manual

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

En otra terminal:

```powershell
npm ci
npm run dev
```

Las cuentas de los datos de prueba están en
[`docs/USUARIOS_DE_PRUEBA.md`](docs/USUARIOS_DE_PRUEBA.md). Úsalos solo en una
base de desarrollo.

## Base de datos

SQLite se crea sola en `backend/data/manager_stock.db` (ruta configurable con
`MANAGER_STOCK_DB`) y se migra al arrancar con las migraciones numeradas de
`database/migrations/` ([ADR-004](docs/adr/ADR-004-migraciones-numeradas.md)).
Con `MANAGER_STOCK_DATABASE_URL=postgresql://…` la API usa PostgreSQL y crea el
esquema de `database/postgres/schema.sql`. Tras agregar una migración:

```powershell
.\.venv\Scripts\python.exe scripts\generate_postgres_schema.py
```

Copias de seguridad, restauración y SUPERADMIN: [`docs/operations/`](docs/operations/README.md).
Modelo de datos: [`docs/data/`](docs/data/README.md).

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q   # backend, con bases SQLite temporales
npm test                                   # frontend (Vitest)
npm run typecheck
npm run format:check
npm run build
node scripts/test_permissions.cjs
node scripts/test_sale_metrics.cjs
```

La CI corre todo esto en cada PR, más el backend sobre PostgreSQL 17, la
comprobación del esquema de PostgreSQL y del contrato OpenAPI, y la auditoría
de dependencias. Detalle en [`docs/testing/`](docs/testing/README.md).

## API

El contrato está en [`docs/api/openapi.json`](docs/api/openapi.json), generado
desde el código con `python scripts/export_openapi.py`. Autenticación y
códigos de error: [`docs/api/`](docs/api/README.md).

## Despliegue

`Dockerfile` (web y API en un solo servicio) y guías en
[`docs/operations/despliegue.md`](docs/operations/despliegue.md) y
[`docs/operations/prueba-gratis.md`](docs/operations/prueba-gratis.md).
Mercado Pago: [`docs/operations/suscripciones-mercadopago.md`](docs/operations/suscripciones-mercadopago.md).

App de Android: `npm run android:apk` compila la web con `.env.android`
(dirección del servidor publicado), la copia a `android/` y arma
`android/app/build/outputs/apk/debug/app-debug.apk`. Necesita JDK 21 y el SDK de
Android; el APK se firma con la llave de depuración, así que sirve para
instalar a mano pero no para la tienda de Google.

## Documentación

| Tema | Dónde |
|---|---|
| Arquitectura | [`docs/architecture/`](docs/architecture/README.md) |
| Decisiones (ADR) | [`docs/adr/`](docs/adr/README.md) |
| Requisitos y backlog | [`docs/backlog.md`](docs/backlog.md) |
| Sprints | [`docs/sprints/`](docs/sprints/README.md) |
| Seguridad | [`docs/security/`](docs/security/README.md) y [SECURITY.md](SECURITY.md) |
| Evidencias | [`docs/evidence/`](docs/evidence/README.md) |
| Uso de IA | [`docs/declaracion-ia.md`](docs/declaracion-ia.md) |
| Facturación en Colombia | [`docs/facturacion-colombia.md`](docs/facturacion-colombia.md) |

## Autores

| Integrante | GitHub | Rol | Responsable de |
|---|---|---|---|
| Frank Junior Benítez Mosquera | [@JUNI00R89](https://github.com/JUNI00R89) | Líder técnico / dueño del repositorio | Estructura, backend núcleo, catálogo, inventario, cierre y release |
| Fabián Marín Montoya | [@FABIAN-00906](https://github.com/FABIAN-00906) | Responsable de calidad y seguridad | CI, pruebas, seguridad, ventas y caja, suscripciones, plataforma |
| Miguel Ángel Castilla Bedoya | [@Macabe-ai](https://github.com/Macabe-ai) | Representante del equipo / frontend | Shell del frontend, restaurante, hotel, servicios, manual de usuario |

Reglas de colaboración en [CONTRIBUTING.md](CONTRIBUTING.md) y responsables
por ruta en [.github/CODEOWNERS](.github/CODEOWNERS). Licencia en [LICENSE](LICENSE)
y atribuciones de terceros en [ATTRIBUTIONS.md](ATTRIBUTIONS.md).
