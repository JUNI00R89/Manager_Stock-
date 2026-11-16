# ADR-003: Esquema creado desde código con migraciones idempotentes al arrancar

| Campo | Contenido |
|---|---|
| Estado | Reemplazado parcialmente por [ADR-004](ADR-004-migraciones-numeradas.md) (los cambios nuevos van como migración numerada) |
| Fecha | 2026-11-13 |
| Responsable | Frank Junior Benítez Mosquera |

## Contexto

La guía ADSO (§2.2 y §5.1) recomienda una carpeta `/migrations` con
migraciones ordenadas y reversibles, nombradas por fecha o secuencia
(p. ej. `20260721_add_audit_log`).

El prototipo crea la base de otra forma:

1. `database/schema.sql` define las 45 tablas de todos los módulos con
   `CREATE TABLE IF NOT EXISTS`.
2. `backend/core/schema.py` (`init_database`) ejecuta ese archivo y luego
   aplica migraciones en el mismo código: agrega columnas que faltan
   (`ALTER TABLE ... ADD COLUMN`) y reconstruye tablas cuando SQLite no
   permite cambiar una restricción (`products`, `inventory_movements`,
   `sale_items`), conservando todas las filas.
3. Se ejecuta al arrancar la API (`lifespan`) y en los scripts. Repetirlo no
   cambia nada (idempotente).

Las bases locales de las versiones anteriores ya se actualizaron con este
mecanismo.

## Opciones consideradas

1. **Mantener el mecanismo del prototipo** (esquema + migraciones idempotentes).
2. **Alembic** (migraciones versionadas y reversibles para SQLAlchemy): exige
   introducir SQLAlchemy o escribir cada migración a mano, y reescribir el
   esquema actual como migración inicial.
3. **Archivos SQL numerados** (`migrations/0001_...sql`) con una tabla
   `schema_version`: más simple que Alembic, pero hay que convertir las
   migraciones existentes y no da reversión automática.

## Decisión

Opción 1, portada sin cambios. Es lo que funciona y está probado; la regla del
repositorio oficial es portar sin refactorizar. El esquema completo entra en la
etapa 2 aunque varias tablas se usen en etapas posteriores.

## Consecuencias

**Beneficios**
- Clonar y arrancar crea la base desde cero sin pasos manuales.
- Las bases existentes se actualizan solas y sin perder datos.

**Costos y riesgos**
- No hay historial de versiones del esquema ni reversión (*downgrade*).
- `schema.py` crece con cada cambio y el orden de las migraciones es implícito.
- No cumple literalmente la convención de la guía para `/migrations`; queda
  registrado como PEN-04.

**Revisión prevista:** al migrar a PostgreSQL para el SaaS comercial
(ADR-001), adoptar migraciones versionadas (Alembic u opción 3) con un ADR
nuevo que reemplace a este.

## Trazabilidad

- `database/schema.sql`, `backend/core/schema.py`, `backend/main.py`
  (`prepare_database`).
- Etapa 2 de `docs/plan-etapas.md`; evidencia EV-007.
- Guía ADSO §2.2, §5.1 y verificación 8 de la lista final.
