# Manager Stock

SaaS de inventario, ventas y operación para negocios pequeños en Colombia
(tiendas, comidas, hoteles, servicios y bodegas).

Proyecto formativo SENA – Tecnología en Análisis y Desarrollo de Software (ADSO).

**Estado:** funcional y en cierre. El repositorio se armó por etapas a partir
de un prototipo; cada etapa entró por rama y pull request
([`docs/plan-etapas.md`](docs/plan-etapas.md)). Los cambios están en el
[CHANGELOG](CHANGELOG.md) y lo que falta, en [`docs/pendientes.md`](docs/pendientes.md).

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
