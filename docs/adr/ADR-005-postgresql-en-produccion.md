# ADR-005: PostgreSQL en producción, SQLite para desarrollo y pruebas

| Campo | Contenido |
|---|---|
| Estado | Aceptado. Complementa a [ADR-001](ADR-001-stack.md) (base de datos) y a [ADR-004](ADR-004-migraciones-numeradas.md) (migraciones) |
| Fecha | 2026-12-03 |
| Responsable | Frank Junior Benítez Mosquera |

## Contexto

ADR-001 eligió SQLite: sin instalación, ideal para desarrollar y probar. Para
vender Manager Stock como servicio en la nube, varios negocios escriben a la vez
sobre la misma base, el servidor puede reiniciarse o cambiar de máquina y las
copias deben hacerse sin detener la API. SQLite en un volumen (`/data`, guía de
despliegue) funciona para una prueba, pero ata la base a un solo disco y a un
solo proceso.

El equipo escogió la opción «web principal en la nube» y retiró el modo
escritorio sin conexión (cierra PEN-16). El prototipo implementó PostgreSQL el
03/12/2026 y el repositorio oficial lo incorpora en la Sincronización 3.

## Opciones consideradas

1. **Seguir solo con SQLite en un volumen**: lo más simple, pero un solo
   proceso, un solo disco y respaldos a cargo de la app.
2. **Pasar todo a PostgreSQL con un ORM (SQLAlchemy) y Alembic**: lo más
   robusto, pero obliga a reescribir todas las consultas y las migraciones.
3. **PostgreSQL detrás de la misma interfaz de `sqlite3`** (lo del prototipo):
   el código sigue escribiendo SQL de SQLite y `backend/core/pg.py` lo traduce.

## Decisión

Opción 3:

1. Con `MANAGER_STOCK_DATABASE_URL=postgresql://...` la API usa PostgreSQL;
   sin ella usa SQLite (desarrollo, pruebas y la prueba gratis en Render).
2. `backend/core/pg.py` traduce parámetros `?`, `BEGIN IMMEDIATE`,
   `CURRENT_TIMESTAMP`, `LIKE`, `INSERT OR IGNORE` y las funciones de fecha, y
   devuelve filas que se leen como `sqlite3.Row`.
3. SQLite sigue siendo la fuente del esquema. `database/postgres/schema.sql`
   se genera con `scripts/generate_postgres_schema.py` y la CI falla si quedó
   desactualizado. Las migraciones numeradas (ADR-004) se aplican en las dos
   bases.
4. El código nuevo usa SQL portable: `RETURNING id` en vez de `lastrowid`,
   `ON CONFLICT` en vez de `INSERT OR REPLACE`, `GROUP BY` completo.
5. Con PostgreSQL los respaldos los hace el proveedor; los de la app
   (`backend/backups.py`) son solo para SQLite.

## Consecuencias

**Beneficios**
- Varios procesos y negocios escriben a la vez; la base no depende del disco
  del servidor web.
- Se conserva todo el código y las pruebas existentes: la CI corre la suite
  completa en SQLite y otra vez en PostgreSQL 17 (verificado también en local
  el 03/12/2026: 45 pruebas, 5 omitidas).

**Costos y riesgos**
- La traducción cubre lo que el código usa hoy; una consulta nueva propia de
  SQLite puede fallar solo en PostgreSQL. La CI lo detecta.
- Escrituras serializadas con un candado global (`pg_advisory_xact_lock`),
  igual que SQLite; si la carga crece, usar un candado por negocio.
- Una conexión por petición (sin *pool*) por ahora.
- El `Dockerfile` y la guía de despliegue siguen con SQLite en `/data` hasta
  elegir el proveedor de PostgreSQL (PEN-39). Cada migración nueva obliga a
  regenerar el esquema de PostgreSQL (PEN-38 para el PR #10).

## Trazabilidad

- `backend/core/pg.py`, `backend/core/db.py`, `backend/core/config.py`,
  `backend/main.py` (`prepare_database`), `backend/migrations.py`.
- `database/postgres/schema.sql`, `scripts/generate_postgres_schema.py`.
- `backend/tests/conftest.py` (`MANAGER_STOCK_TEST_POSTGRES`),
  `backend/tests/test_postgres_compat.py`, trabajo `postgres` de
  `.github/workflows/ci.yml`.
