# ADR-004: Migraciones SQL numeradas con control de versión y respaldo previo

| Campo | Contenido |
|---|---|
| Estado | Aceptado. Reemplaza parcialmente a [ADR-003](ADR-003-esquema-desde-codigo.md) |
| Fecha | 2026-11-16 |
| Responsable | Frank Junior Benítez Mosquera |

## Contexto

ADR-003 aceptó el mecanismo original del prototipo: `database/schema.sql` más
migraciones idempotentes escritas dentro de `backend/core/schema.py`, sin
historial de versiones (PEN-04). La guía ADSO (§2.2 y §5.1) pide migraciones
ordenadas, identificables por secuencia y descripción.

Entre el 13 y el 16 de noviembre el prototipo adoptó migraciones numeradas para
todos los cambios de esquema nuevos (clientes, devoluciones, cobro de citas,
horarios, revisión de conteos, idempotencia de ventas y pagos digitales). El
repositorio oficial las incorpora en la etapa de sincronización.

## Opciones consideradas

1. **Seguir solo con ADR-003**: el historial del esquema quedaría implícito.
2. **Alembic**: versionado completo con reversión, pero exige SQLAlchemy o
   reescribir el esquema existente como migración inicial.
3. **Archivos SQL numerados con tabla de control** (lo que adoptó el prototipo).

## Decisión

Opción 3, conservando el arranque de ADR-003 para el esquema base:

1. `init_database()` crea el esquema base (`schema.sql`) y aplica las
   migraciones heredadas de `schema.py`, como antes.
2. `backend/migrations.py` aplica después `database/migrations/NNN_descripcion.sql`
   en orden. Cada archivo corre en su propia transacción y se registra en la
   tabla `schema_migrations` con su checksum SHA-256.
3. Una migración ya aplicada **no se puede modificar**: si cambia su checksum
   la API no arranca. Un cambio nuevo siempre es un archivo nuevo.
4. Antes de aplicar migraciones pendientes sobre una base que ya tiene datos,
   `prepare_database()` crea un respaldo verificado (`backend/backups.py`).
5. Las ocho migraciones del prototipo (001 a 008) entran completas en la
   sincronización, aunque varias tablas se usen en etapas posteriores, para
   que el esquema del repositorio oficial sea idéntico al del prototipo.

6. **Numeración (actualizada el 29/11/2026).** Las migraciones que vienen del
   prototipo conservan su número; las que se crean solo en el repositorio
   oficial toman el siguiente número libre **después de las del prototipo**.
   Así el esquema del oficial y el del prototipo coinciden migración por
   migración. Asignación actual:

   | Número | Migración | Origen |
   |---|---|---|
   | 001–008 | Clientes, devoluciones, citas, horarios, conteos, idempotencia, pagos digitales | Prototipo (ya en el oficial) |
   | 009–012 | Fiado, menú por usuario, adicionales, tabla `users` antigua | Prototipo (se portan en la Sincronización 2) |
   | 013–014 | Suscripciones con Mercado Pago y pasarela propia | Oficial (`feat/suscripciones-mercadopago`) |
   | 015 | Solicitudes de plantillas a medida | Oficial (`feat/solicitud-plantilla-a-medida`, de Fabián) |
   | 016 | Sesión «mantener iniciada» y aceptación de términos | Prototipo (013 allí; renumerada en la Sincronización 3) |
   | 017 | Respuestas de operaciones reenviadas (`request_replays`) | Prototipo (014 allí; renumerada en la Sincronización 4) |
   | 018 | Gracia, cancelación, reembolsos, conciliación y correos de la suscripción | Oficial (`feat/pasarela-completa`) |

   Si el prototipo agrega una migración nueva, se acuerda su número antes de
   portarla. Renumerar una migración ya aplicada obliga a recrear esa base,
   porque el registro usa el nombre del archivo.

## Consecuencias

**Beneficios**
- Historial ordenado y verificable de los cambios de esquema (cierra PEN-04
  para los cambios nuevos).
- Cada migración es atómica y no se puede alterar en silencio.
- Siempre hay una copia de la base antes de migrar.

**Costos y riesgos**
- Conviven dos mecanismos: el esquema base y las migraciones de `schema.py`
  (ADR-003) y las migraciones numeradas. Los cambios nuevos solo van como
  migración numerada.
- No hay reversión automática (*downgrade*): para deshacer se restaura el
  respaldo con `scripts/restore_database.py`.

## Trazabilidad

- `backend/migrations.py`, `database/migrations/`, `backend/backups.py`,
  `backend/main.py` (`prepare_database`).
- Etapa 4b (sincronización) de `docs/plan-etapas.md`; evidencia EV-013.
- Guía ADSO §2.2, §5.1 y verificación 8 de la lista final.
