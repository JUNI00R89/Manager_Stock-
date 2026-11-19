# Matriz de evidencias

Cada evidencia enlaza un requisito con su prueba y el commit o PR que la
produjo. Convención de IDs según la guía: EV-### (evidencia), CP-## (caso de
prueba), ADR-### (decisión), DEP-## (despliegue).

| ID | Requisito / elemento trazado | Prueba / evidencia | Commit / PR | Responsable del módulo | Estado |
|---|---|---|---|---|---|
| EV-001 | Gobierno del repositorio (guía ADSO §3, §6, §7) | Revisión del PR de la etapa 0: archivos raíz, CODEOWNERS y plantillas | PR #1 | Frank Junior Benítez Mosquera | Aceptada |
| EV-002 | Decisiones técnicas documentadas (guía §9.1, verificación 14) | ADR-001 y ADR-002 en `docs/adr/` | PR #1 | Frank Junior Benítez Mosquera | Aceptada |
| EV-003 | CI/CD: instalación desde lockfile, pruebas, build y auditoría de dependencias (guía §12) | Ejecución del workflow `CI` en el PR de la etapa 1 (pestaña Actions) | PR #2 | Fabián Marín Montoya | Aceptada |
| EV-004 | Autenticación segura: registro, login, límites contra fuerza bruta, CORS solo loopback, purga de sesiones vencidas | `backend/tests/test_auth_security.py` | Commit `e2acb1c` (rama `feat/backend-nucleo`) | Frank Junior Benítez Mosquera | En revisión |
| EV-005 | Configuración del negocio, dashboard, bitácora, empleados, roles personalizados, permisos por rol y cambio de tipo de negocio | `backend/tests/test_business_core.py` | Commit `be6792e` | Frank Junior Benítez Mosquera | En revisión |
| EV-006 | Negocio suspendido y soporte del propietario | `backend/tests/test_support_owner.py` | Commit `a75c2c7` | Fabián Marín Montoya | En revisión |
| EV-007 | Esquema reproducible desde cero (guía §15, verificación 8) | `init_database()` dos veces sobre base vacía (48 tablas, idempotente) y ADR-003 | Commit `63772fe` | Frank Junior Benítez Mosquera | En revisión |
| EV-008 | Interfaz base: componentes `ui`, contextos, permisos por rol y ruta, servicio de datos, configuración inicial, dashboard y utilidades de pronóstico y riesgo | `npm test` (15 archivos, 103 pruebas) y `npm run build` | Rama `feat/frontend-base` | Miguel Ángel Castilla Bedoya | En revisión |
| EV-009 | Flujo en la app real: registro → configuración inicial → dashboard → configuración, usuarios y roles, bitácora → 404 en ruta no portada → cierre e inicio de sesión | Verificación manual en el navegador integrado con backend y Vite en local (13/11/2026) | Rama `feat/frontend-base` | Miguel Ángel Castilla Bedoya | En revisión |
| EV-010 | Suscripciones: solicitud del propietario, confirmación y renovación mensual por el SUPERADMIN, referencias de pago únicas, vencimientos, cancelación y links de pago solo https | `backend/tests/test_subscriptions.py` y `src/app/pages/Subscription.test.ts` | Rama `feat/suscripciones` | Fabián Marín Montoya | En revisión |
| EV-011 | Planes en la landing y solicitud de plan desde `/subscription` en la app real | Verificación manual en el navegador integrado con backend y Vite en local (13/11/2026) | Rama `feat/suscripciones` | Fabián Marín Montoya | En revisión |
| EV-012 | Correcciones del prototipo en lo ya portado: usuarios del plan en una transacción, referencias de pago, renovación con solicitud pendiente, citas cobradas al cambiar de tipo | `test_user_plan_limit.py`, `test_subscriptions.py`, `test_business_core.py` | Rama `chore/sincronizar-prototipo` | Frank Junior Benítez Mosquera | En revisión |
| EV-013 | Migraciones numeradas (guía §5.1) y respaldo previo | `prepare_database()` dos veces sobre base vacía (8 migraciones, idempotente) y sobre base antigua (crea respaldo antes de migrar); ADR-004 | Rama `chore/sincronizar-prototipo` | Frank Junior Benítez Mosquera | En revisión |
| EV-014 | Copias de seguridad verificadas y restauración | `test_backup_copy.py`; `backup_database.py` y `restore_database.py` probados a mano sobre base temporal | Rama `chore/sincronizar-prototipo` | Frank Junior Benítez Mosquera | En revisión |
| EV-015 | Calidad estática del frontend (guía §12) | `npm run format:check` y `npm run typecheck` en el CI | Rama `chore/sincronizar-prototipo` | Fabián Marín Montoya | En revisión |
| EV-016 | Análisis de seguridad y calidad con hallazgos y su corrección | `docs/security/informe-hallazgos-2026-11-15.md` | Rama `chore/sincronizar-prototipo` | Fabián Marín Montoya | En revisión |
| EV-017 | Catálogo: productos, categorías, fotos, SKU automático e importación desde Excel | `test_product_images.py`, `test_product_import*.py`, `test_sku_auto.py`, `ImportProductsDialog.test.tsx` | Rama `feat/catalogo` | Frank Junior Benítez Mosquera | En revisión |
| EV-018 | Permiso de existencias en el catálogo (hallazgo P1 #1) | `test_catalog_stock_permission.py` | Rama `feat/catalogo` | Frank Junior Benítez Mosquera | En revisión |
| EV-019 | Producto creado sin código en la app real (SKU generado `BEB-0001`), diálogo de importación y plantilla Excel | Verificación manual en el navegador integrado con backend y Vite en local (19/11/2026) | Rama `feat/catalogo` | Frank Junior Benítez Mosquera | En revisión |
| EV-020 | Ventas y caja: turnos, ventas con descuentos e impuesto, pagos mixtos y locales, devoluciones | `test_cash_sessions.py`, `test_flow_sale_cash_report.py`, `test_pagos_locales.py`, `test_return_permissions.py`, `test_custom_roles.py` | Rama `feat/ventas-caja` | Fabián Marín Montoya | En revisión |
| EV-021 | Clientes y preparación de facturación electrónica (sin emisión fiscal) | `test_commerce.py`, `test_cashier_customers.py`, `docs/facturacion-colombia.md` | Rama `feat/ventas-caja` | Fabián Marín Montoya | En revisión |
| EV-022 | Hallazgos P1 #3 y P2 #4 corregidos | `test_sales_review_findings.py` | Rama `feat/ventas-caja` | Fabián Marín Montoya | En revisión |
| EV-023 | Flujo en la app real: abrir caja, venta con Nequi y referencia (stock 24 → 22, total con IVA), listado y detalle de la venta, reportes, clientes, facturación, alertas y POS; dashboard sin aviso de error | Verificación manual en el navegador integrado con backend y Vite en local (19/11/2026) | Rama `feat/ventas-caja` | Fabián Marín Montoya | En revisión |
