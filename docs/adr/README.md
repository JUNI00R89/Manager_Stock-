# Decisiones de arquitectura (ADR)

Cada decisión técnica relevante se registra como `ADR-###-titulo.md` con los
campos de la guía: título, estado (Propuesto / Aceptado / Reemplazado /
Rechazado), contexto, opciones, decisión, consecuencias y trazabilidad.

| ADR | Decisión | Estado |
|---|---|---|
| [ADR-001](ADR-001-stack.md) | FastAPI + SQLite en el backend y React/Vite en el frontend | Aceptado; la base de producción la define ADR-005 |
| [ADR-002](ADR-002-flujo-de-ramas.md) | `main` protegida y ramas cortas por tema | Aceptado |
| [ADR-003](ADR-003-esquema-desde-codigo.md) | Esquema creado desde código con migraciones idempotentes al arrancar | Reemplazado parcialmente por ADR-004 |
| [ADR-004](ADR-004-migraciones-numeradas.md) | Migraciones SQL numeradas con control de versión y respaldo previo | Aceptado |
| [ADR-005](ADR-005-postgresql-en-produccion.md) | PostgreSQL en producción y SQLite para desarrollo y pruebas, con traducción del SQL | Aceptado |
| [ADR-006](ADR-006-web-principal-y-android.md) | La web como producto principal y Android como la misma web con Capacitor | Aceptado |
| [ADR-007](ADR-007-sin-plan-gratis-con-prueba.md) | Sin plan gratis; un mes de prueba en el plan Emprendedor | Aceptado |
