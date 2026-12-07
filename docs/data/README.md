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

## Migraciones numeradas

Desde la etapa 4b los cambios de esquema van en `database/migrations/NNN_*.sql`
y los aplica `backend/migrations.py`, registrándolos en `schema_migrations`
([ADR-004](../adr/ADR-004-migraciones-numeradas.md)).

| Migración | Cambio | Módulo |
|---|---|---|
| 001_customers_billing | Clientes, operaciones de cliente, perfil y borradores de facturación | Ventas |
| 002_sale_returns | Devoluciones de venta, sus líneas y pagos | Ventas |
| 003_service_checkout | Venta asociada a la cita y líneas de servicio | Servicios |
| 004_professional_schedule | Descanso entre citas, días libres y revisión de horario | Servicios |
| 005_count_reviews | Idempotencia y aprobación de conteos físicos | Inventario |
| 006_service_returns | Montos devueltos de servicios | Servicios |
| 007_sale_request_hash | Huella del contenido de la venta (idempotencia) | Ventas |
| 008_digital_payment_provider | Proveedor y referencia de pagos digitales | Ventas |
| 013_mercadopago_subscriptions | Suscripciones con Mercado Pago, sin plan gratis y con prueba de un mes | Suscripciones |
| 014_mercadopago_own_checkout | Pasarela de pago propia con Mercado Pago | Suscripciones |
| 015_template_requests | Solicitudes de plantillas a medida | Plantillas |

Los números 009 a 012 quedan reservados para las migraciones del prototipo
(fiado, menú por usuario, adicionales y tabla `users` antigua); ver la regla en ADR-004.
