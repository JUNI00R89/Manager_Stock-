# Decisiones de arquitectura (ADR)

Cada decisión técnica relevante se registra como `ADR-###-titulo.md` con los
campos de la guía: título, estado (Propuesto / Aceptado / Reemplazado /
Rechazado), contexto, opciones, decisión, consecuencias y trazabilidad.

| ADR | Decisión | Estado |
|---|---|---|
| [ADR-001](ADR-001-stack.md) | FastAPI + SQLite en el backend y React/Vite en el frontend | Reemplazado parcialmente por ADR-005 |
| [ADR-002](ADR-002-flujo-de-ramas.md) | `main` protegida y ramas cortas por tema | Aceptado |
| [ADR-003](ADR-003-esquema-desde-codigo.md) | Esquema creado desde código con migraciones idempotentes al arrancar | Reemplazado parcialmente por ADR-004 |
| [ADR-004](ADR-004-migraciones-numeradas.md) | Migraciones SQL numeradas con control de versión y respaldo previo | Aceptado |
| [ADR-005](ADR-005-web-android-postgresql.md) | Web como producto principal, Android como la misma web y PostgreSQL en producción | Aceptado |
