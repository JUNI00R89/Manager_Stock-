# Datos

Modelo de datos, diccionario de tablas y diagramas de la base SQLite. El
esquema vive en `database/schema.sql` y en las migraciones de
`backend/core/schema.py`.

## Cómo se crea la base

`init_database()` (en `backend/core/schema.py`) ejecuta `database/schema.sql`
y aplica las migraciones idempotentes. Se llama al arrancar la API y desde los
scripts; ver [ADR-003](../adr/ADR-003-esquema-desde-codigo.md).

| Variable | Valor por defecto | Uso |
|---|---|---|
| `MANAGER_STOCK_DB` | `backend/data/manager_stock.db` | Archivo SQLite. Las fotos subidas quedan en `uploads/` junto a él. |

Cada negocio tiene sus datos separados por `business_id`. Tablas del núcleo:
`businesses`, `auth_users`, `auth_sessions`, `custom_roles`,
`business_type_transitions`, `business_subscriptions`,
`subscription_payments`, `support_cases`, `support_messages`, `audit_log`,
`platform_audit`. El diccionario completo se escribe en la etapa de cierre.
