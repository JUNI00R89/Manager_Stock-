# Declaración de uso de inteligencia artificial

Declaración según la guía ADSO (§13.2). Declarar el uso de IA no invalida el
trabajo; cada responsable de módulo debe comprender, verificar y poder
sustentar lo que se entrega.

**Herramienta:** Claude Code (Anthropic), asistente de programación en la
terminal, usado bajo supervisión del equipo en el equipo de Frank.

**Modalidad general:** la IA analiza el prototipo, porta los archivos que el
equipo aprueba, redacta documentación y ejecuta las pruebas. El equipo decide
el alcance, revisa y mezcla cada pull request en GitHub.

## Registro por etapa

### Etapa 0 — `chore/base-repo`

| Campo | Contenido |
|---|---|
| Uso realizado | Análisis del prototipo (dependencias, pruebas, archivos a excluir); creación del repositorio; redacción de configuración, licencia, CHANGELOG, CONTRIBUTING, SECURITY, CODEOWNERS, plantillas, estructura de `docs/`, plan de etapas, registro de pendientes y ADR-001/002. |
| Partes afectadas | `.gitignore`, `.gitattributes`, `README.md`, `.env.example`, `package.json`, `package-lock.json` (regenerado sin Electron), `vite.config.ts` (sin el resolvedor de Figma), `LICENSE`, `ATTRIBUTIONS.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.github/*`, `docs/*`. Copiados sin cambios del prototipo: `tsconfig.json`, `postcss.config.mjs`, `vitest.config.ts`, `pytest.ini`, `backend/requirements*.txt`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Frank Junior Benítez Mosquera (líder técnico) |

### Etapa 1 — `ci/pipeline`

| Campo | Contenido |
|---|---|
| Uso realizado | Redacción del workflow de GitHub Actions; ejecución local de `npm ci`, Vitest, pytest, `npm audit` y `pip-audit` para comprobar los pasos; registro de las vulnerabilidades encontradas. |
| Partes afectadas | `.github/workflows/ci.yml`, `docs/testing/README.md`, `docs/pendientes.md`, `docs/evidence/README.md`, `docs/plan-etapas.md`, `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Fabián Marín Montoya (responsable de calidad y seguridad) |

### Etapa 2 — `feat/backend-nucleo`

| Campo | Contenido |
|---|---|
| Uso realizado | Lectura del núcleo del prototipo y copia sin cambios; recorte de la lista de routers de `backend/main.py` a los ya portados; redacción de dos pruebas nuevas (`test_business_core.py`, `test_support_owner.py`); ADR-003; documentación de datos, operación y pruebas; quitar del CI la excepción de pytest. |
| Partes afectadas | Copiados sin cambios: `database/schema.sql`, `backend/__init__.py`, `backend/core/*`, `backend/schemas.py`, `backend/routers/{auth,business,support,system}.py`, `backend/services/{business_types,catalog,subscriptions,support}.py`, `backend/tests/{conftest,test_auth_security}.py`, `scripts/{create_superadmin,backup_database}.py`. Modificado: `backend/main.py` (solo la lista de routers). Nuevos: `backend/tests/test_business_core.py`, `backend/tests/test_support_owner.py`, `docs/adr/ADR-003-esquema-desde-codigo.md`, `docs/*`, `.github/workflows/ci.yml`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Frank Junior Benítez Mosquera (backend núcleo); Fabián Marín Montoya (seguridad y soporte) |

### Etapa 3 — `feat/frontend-base`

| Campo | Contenido |
|---|---|
| Uso realizado | Cálculo de los archivos que necesitan las páginas de la etapa (imports transitivos); revisión de los archivos buscando URLs, credenciales, HTML inyectado y restos de Figma, y lectura de contextos, permisos, shell y rutas; copia sin cambios; recorte de `routes.tsx` a las páginas portadas; verificación en el navegador integrado con backend y Vite locales; quitar del CI las excepciones de frontend; documentación. |
| Partes afectadas | Copiados sin cambios: `index.html`, `src/main.tsx`, `src/styles/*` (sin `globals.css`, que no se usaba), `src/test/setup.ts`, `src/app/App.tsx`, `src/app/components/{AppShell,Layout,AppErrorBoundary,ConfirmActionDialog,SupportCenter}.tsx`, `src/app/components/{ui,motion,dashboard}/*`, `src/app/context/*`, `src/app/security/*`, `src/app/services/{dataService,desktop}.ts`, `src/app/utils/{errors,notifications,restaurantFormat,types,productImage,commercialScience,productRisk,revenueForecast}.ts`, páginas `LandingPage`, `Downloads`, `Login`, `Register`, `BusinessSetup`, `SuspendedBusiness`, `Dashboard`, `Settings`, `UsersRoles`, `ActivityLog`, y sus pruebas. Modificado: `src/app/routes.tsx` (solo imports y rutas). También: `.github/workflows/ci.yml`, `docs/*`, `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Miguel Ángel Castilla Bedoya (frontend) |

### Etapa 4 — `feat/suscripciones`

| Campo | Contenido |
|---|---|
| Uso realizado | Lectura del router, la prueba y la página de suscripciones del prototipo; copia sin cambios; registro del router en `backend/main.py` y de la ruta en `routes.tsx`; verificación en el navegador integrado (planes en la landing y solicitud de plan); documentación. |
| Partes afectadas | Copiados sin cambios: `backend/routers/subscriptions.py`, `backend/tests/test_subscriptions.py`, `src/app/pages/Subscription.tsx`, `src/app/pages/Subscription.test.ts`. Modificados: `backend/main.py` y `src/app/routes.tsx` (solo registro). También: `docs/*`, `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Fabián Marín Montoya (suscripciones) |

### Etapa 4b — `chore/sincronizar-prototipo`

| Campo | Contenido |
|---|---|
| Uso realizado | Revisión de los PR #9 a #16 del prototipo y comparación archivo por archivo con lo ya portado; copia de las versiones nuevas; unión manual de `backend/main.py` (migraciones y respaldos sin los routers de etapas futuras); ajuste de `test_business_core.py` al nuevo comportamiento transaccional; Prettier y formato; recorte de `routes.tsx` (nuevo formato con carga diferida); pasos de formato y tipos en el CI; adaptación del documento de revisión técnica como informe de hallazgos; ADR-004 y documentación. |
| Partes afectadas | Backend: `core/{db,schema,security,middleware}.py`, `routers/{business,subscriptions,system}.py`, `services/{business_types,subscriptions}.py`, `backups.py`, `migrations.py`, `main.py`, `database/migrations/*`, `scripts/{backup,restore}_database.py`, pruebas `test_colombia_time`, `test_user_plan_limit`, `test_backup_copy`, `test_subscriptions`, `test_business_core`. Frontend: archivos ya portados de `src/`, `commerce.ts`, `SaleReturnsPanel.tsx`, `restaurantStorage.ts`, `saleMetrics.ts`, `serviceSchedule.ts`, `desktopAccounts.test.ts`, `index.html`, `public/`. Configuración: `package.json`, `package-lock.json`, `.prettierrc.json`, `.git-blame-ignore-revs`, `.env.example`, `.github/workflows/ci.yml`. Documentación: `docs/*`, `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Frank Junior Benítez Mosquera (sincronización y datos); Fabián Marín Montoya (seguridad, CI e informe de hallazgos) |

### Nota de autoría de las etapas 2 y 4

Parte del código portado en las etapas 2 y 4 lo escribió **Fabián Marín
Montoya** en el prototipo, aunque en el repositorio oficial quedó en commits a
nombre de Frank (el historial no se reescribe):

| Contenido | Commit del prototipo |
|---|---|
| Renovación mensual, historial de pagos y links de pago de suscripciones | `19c4a06` |
| Tabla de permisos del middleware con una sola consulta por petición | `c3345a0` |
| Lifespan, limpieza de sesiones vencidas y script de SUPERADMIN | `06df75e` |
| Ejecutar todas las pruebas con pytest (`conftest.py`) en Node 22+ y Windows | `97fdeb2` |

Desde la etapa 5, lo que escribe otro integrante se sube con esa persona como
autor (ver `CONTRIBUTING.md`).

### Etapa 5 — `feat/catalogo`

| Campo | Contenido |
|---|---|
| Uso realizado | Lista de archivos y dependencias del catálogo, revisión de autoría en el historial del prototipo y con Frank: el formulario de producto (`NewProduct.tsx`) y el recorte de fotos (`PhotoCropper.tsx`) los escribió Miguel y van en un commit con él como autor; el resto es de Frank, copia sin cambios, registro del router y de las rutas, prueba nueva `test_catalog_stock_permission.py` (parte de catálogo de la prueba de la revisión técnica), verificación en el navegador integrado y documentación. |
| Partes afectadas | Copiados sin cambios: `backend/schemas.py`, `backend/requirements.txt`, `backend/services/{catalog,inventory,product_import}.py`, `backend/routers/catalog.py`, `backend/tests/{test_product_images,test_product_import,test_product_import_parse,test_sku_auto}.py`, `src/app/pages/{Products,NewProduct}.tsx`, `src/app/components/{PhotoCropper,ImportProductsDialog}.tsx` y su prueba. Modificados: `backend/main.py` y `src/app/routes.tsx` (solo registro). Nuevo: `backend/tests/test_catalog_stock_permission.py`. También `CONTRIBUTING.md`, `ATTRIBUTIONS.md`, `docs/*`, `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Frank Junior Benítez Mosquera (catálogo); Miguel Ángel Castilla Bedoya (formulario de producto y recorte de fotos) |

### Etapa 6 — `feat/ventas-caja`

| Campo | Contenido |
|---|---|
| Uso realizado | Lista de archivos y dependencias de ventas, caja, clientes, facturación y devoluciones; revisión de autoría con Frank (en el historial del prototipo todo figura con su correo); copia sin cambios en commits separados por autor; registro en `backend/main.py` (incluye los nombres que `commerce.py` y `returns.py` leen de `main`) y en `routes.tsx`; prueba nueva `test_sales_review_findings.py`; verificación en el navegador integrado; documentación. |
| Autoría | **Fabián Marín Montoya**: backend de ventas, caja y devoluciones (`routers/{sales,cash}.py`, `services/{sales,cash}.py`, `returns.py`), clientes y facturación (`commerce.py`, `docs/facturacion-colombia.md`, páginas `Customers`, `Billing`, `CustomerPicker`) y sus pruebas. **Miguel Ángel Castilla Bedoya**: punto de venta (`POS.tsx`, `BarcodeScanner.tsx`, `SavedCarts.tsx`, `quickCash.ts`). **Frank Junior Benítez Mosquera**: páginas de ventas, detalle, nueva venta, reportes y alertas, utilidades CSV y de pagos, registro en `main.py` y rutas, prueba de los hallazgos #3 y #4 y documentación. |
| Partes afectadas | Copiados sin cambios: los archivos listados en «Autoría» y las pruebas `test_cash_sessions`, `test_custom_roles`, `test_flow_sale_cash_report`, `test_pagos_locales`, `test_return_permissions`, `test_commerce`, `test_cashier_customers`, `csv.test.ts`, `paymentLabel.test.ts`, `quickCash.test.ts`. Modificados: `backend/main.py` y `src/app/routes.tsx` (solo registro). Nuevo: `backend/tests/test_sales_review_findings.py`. También `ATTRIBUTIONS.md`, `docs/*`, `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Fabián Marín Montoya (ventas, caja y clientes); Miguel Ángel Castilla Bedoya (punto de venta) |

### Etapa 7 — `feat/inventario-bodega`

| Campo | Contenido |
|---|---|
| Uso realizado | Lista de archivos y dependencias de inventario, bodega y proveedores; ensayo previo en una copia aparte; revisión de autoría con Frank (en el historial del prototipo todo figura con su correo); copia sin cambios en commits separados por autor; registro en `backend/main.py` (incluye los nombres que `count_reviews.py` lee de `main`) y en `routes.tsx`; corrección del Resumen de bodega portada del prototipo (`8e53cef`) con su prueba; recorrido de las pantallas en la app real con Chromium automatizado; documentación. |
| Autoría | **Miguel Ángel Castilla Bedoya**: backend de inventario y bodega (`routers/{inventory,inventory_counts,inventory_reports,inventory_transfers}.py`, `count_reviews.py`), proveedores y órdenes de compra (`routers/{suppliers,purchase_orders}.py`) y las pruebas `test_inventory_cost.py` y `test_business_type_cleanup.py`. **Frank Junior Benítez Mosquera**: pantallas de bodega, movimientos y proveedores (`pages/warehouse/*`, `pages/inventory/Movements.tsx`, `pages/{Suppliers,NewSupplier}.tsx`, `components/ui/checkbox.tsx`), corrección del Resumen de bodega y `test_inventory_overview.py`, registro en `main.py` y rutas, y documentación. |
| Partes afectadas | Copiados sin cambios: los archivos listados en «Autoría» y `pages/warehouse/shared.test.ts`. Modificados: `backend/main.py` y `src/app/routes.tsx` (solo registro) y `backend/routers/inventory.py` (corrección del prototipo). Nuevo en el oficial: `backend/tests/test_inventory_overview.py`. También `docs/*` y `CHANGELOG.md`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Miguel Ángel Castilla Bedoya (backend de inventario, bodega y proveedores); Frank Junior Benítez Mosquera (pantallas) |

### Sincronización 2 — `chore/sincronizar-prototipo-2`

| Campo | Contenido |
|---|---|
| Uso realizado | Revisión de los PR #17 a #30 del prototipo; clasificación archivo por archivo frente al oficial (copiar, fusionar o nuevo); fusión de tres vías de los archivos con cambios propios del oficial (Mercado Pago y etapa 7), resolviendo conflictos en `middleware.py`, `main.py`, `Layout.tsx`, `Products.tsx` y `routes.tsx` sin perder las funciones por plan ni el webhook; adaptación de dos pruebas a la regla «sin plan gratis»; actualización de react-router revisando el lockfile; activación de TypeScript estricto; verificación en el navegador integrado; documentación. |
| Autoría | Frank Junior Benítez Mosquera. En el prototipo, todos los cambios traídos figuran con su correo, salvo tres commits del PR #30 (escáner con ficha rápida, producto escaneado que se queda en pantalla y Android) que aparecen con autor «Claude»: se escribieron con asistencia de IA en una sesión de Frank y aquí quedan a su nombre, con el uso de IA declarado en este archivo. Android no se porta. |
| Partes afectadas | Backend: `main.py`, `core/{middleware,security}.py`, `routers/{auth,business,catalog,sales,inventory,commerce,returns,count_reviews,customer_credit,product_options}.py`, `services/{cash,sales,product_options}.py`, `schemas.py`, `backups.py`, `database/schema.sql`, migraciones 009–012, `scripts/backup_database.py` y pruebas. Frontend: pantallas, contextos y servicios ya portados, 16 archivos nuevos y sus pruebas, `package.json`, `package-lock.json`, `tsconfig.json`. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Frank Junior Benítez Mosquera (sincronización); Fabián Marín Montoya (revisión de seguridad y cuentas) |

### Etapa 8 — `feat/restaurante`

| Campo | Contenido |
|---|---|
| Uso realizado | Comparación del restaurante del prototipo con la rama (que ya tenía la API de mesas, recetas y pedidos); copia de `orders.py` con adicionales, `test_product_options.py`, la capa de datos, el cobro al entregar y las pantallas; registro de las rutas; revisión de cada archivo en busca de credenciales, URLs e HTML inyectado; detección de PEN-32 y PEN-33; verificación en el navegador integrado; documentación. |
| Autoría | Fabián Marín Montoya: API de mesas, recetas y pedidos, adicionales en pedidos, capa de datos y cobro al entregar. Miguel Ángel Castilla Bedoya: pantallas del restaurante. Frank Junior Benítez Mosquera: portado, verificación y documentación. |
| Partes afectadas | `backend/routers/orders.py`, `backend/tests/test_product_options.py`, `src/app/utils/` (restaurante, pedidos, carrito, Firebase inactivo), `src/app/components/PaymentFields.tsx`, `src/app/components/restaurant/`, `src/app/pages/restaurant/`, `src/app/routes.tsx` y documentación. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Fabián Marín Montoya (backend y datos); Miguel Ángel Castilla Bedoya (pantallas); Frank Junior Benítez Mosquera (portado) |

### Etapa 9 — `feat/hotel`

| Campo | Contenido |
|---|---|
| Uso realizado | Inventario del hotel en el prototipo; copia de `hotel.py`, seis pruebas, nueve pantallas, el recibo y las rutas; revisión de cada archivo en busca de credenciales, URLs, SQL armado con texto e HTML inyectado (el recibo usa nodos de texto); adaptación de cuatro pruebas a «sin plan gratis»; verificación en el navegador integrado; documentación. |
| Autoría | Fabián Marín Montoya: API del hotel y sus pruebas. Miguel Ángel Castilla Bedoya: pantallas del hotel. Frank Junior Benítez Mosquera: portado, verificación y documentación. |
| Partes afectadas | `backend/routers/hotel.py`, `backend/main.py`, `backend/tests/test_hotel_*.py`, `backend/tests/test_restaurant_hotel_regressions.py`, `src/app/pages/hotel/`, `src/app/utils/hotelReceipt.ts`, `src/app/routes.tsx` y documentación. |
| Validación humana | |
| Limitaciones | |
| Responsabilidad | Fabián Marín Montoya (backend); Miguel Ángel Castilla Bedoya (pantallas); Frank Junior Benítez Mosquera (portado) |

### Etapa 10 — `feat/servicios-citas`

| Campo | Contenido |
|---|---|
| Uso realizado | Inventario de servicios y citas en el prototipo; copia de `services.py`, `scheduling.py`, `service_checkout.py`, tres pruebas, dos pantallas y tres componentes; registro de los routers en el orden del prototipo (incluido `appointment_router`); revisión de cada archivo en busca de credenciales, URLs, SQL armado con texto e HTML inyectado; adaptación de tres pruebas a «sin plan gratis» y al plan que incluye roles personalizados; `PaymentFields` traído idéntico desde la etapa 8; verificación en el navegador integrado; documentación. |
| Autoría | Frank Junior Benítez Mosquera: API de servicios y sus pruebas. Miguel Ángel Castilla Bedoya: pantallas de servicios y citas. Fabián Marín Montoya: `PaymentFields` (mismo commit de contenido que en la etapa 8). |
| Partes afectadas | `backend/routers/{services,scheduling,service_checkout}.py`, `backend/main.py`, `backend/tests/{test_services_appointments,test_operations,test_revision_tecnica}.py`, `src/app/pages/services/`, `src/app/components/{ProfessionalScheduleDialog,ServiceCheckoutDialog,AppointmentMoveHandle,PaymentFields}.tsx`, `src/app/routes.tsx` y documentación. |
| Validación humana | |
| Limitaciones | `test_sales_api.py` (necesita la plataforma, etapa 11) y `test_edit_catalogs.py` (necesita el hotel, etapa 9) no se traen todavía. |
| Responsabilidad | Frank Junior Benítez Mosquera (backend y portado); Miguel Ángel Castilla Bedoya (pantallas) |

### Etapa 11, parte 1 — `feat/plataforma`

| Campo | Contenido |
|---|---|
| Uso realizado | Inventario de lo que falta del prototipo para la etapa 11 y de qué módulos depende cada archivo; copia de `platform.py`, `PlatformAdmin.tsx` y dos scripts de prueba; registro del router y de la ruta `/platform`; revisión de cada archivo en busca de credenciales, URLs y datos de demostración; paso nuevo en la CI; verificación de la API y de la pantalla con un SUPERADMIN de prueba en una base local; documentación. |
| Autoría | Frank Junior Benítez Mosquera: API de la plataforma, pruebas, CI y documentación. Miguel Ángel Castilla Bedoya: pantalla `PlatformAdmin.tsx` y su ruta, en la rama `feat/plataforma-pantalla`. |
| Partes afectadas | `backend/routers/platform.py`, `backend/main.py`, `src/app/pages/PlatformAdmin.tsx`, `src/app/routes.tsx`, `scripts/test_permissions.cjs`, `scripts/test_sale_metrics.cjs`, `.github/workflows/ci.yml` y documentación. |
| Validación humana | |
| Limitaciones | La prueba de integración completa, `test_edit_catalogs.py`, la prueba de navegador del comercio y los datos de demostración quedan para la parte 2 (PEN-34). |
| Responsabilidad | Frank Junior Benítez Mosquera (backend y pruebas); Miguel Ángel Castilla Bedoya (pantalla) |

### Etapa 11, parte 2 — `feat/plataforma-integracion`

| Campo | Contenido |
|---|---|
| Uso realizado | Copia de `test_sales_api.py`, `test_edit_catalogs.py`, `test_commerce_browser.py` y tres scripts de datos de demostración; adaptación de las dos primeras pruebas a «sin plan gratis» (plan «Sin plan» en solo lectura y activación de un plan antes de operar); revisión de los scripts (bloqueo en producción, sin URLs ni datos reales); ejecución de los scripts en una base temporal, donde se encontró que los negocios de demostración quedaban sin plan; con aprobación del responsable, el seed prepara la base y les activa un plan (PEN-35, cerrado); documentación. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | `backend/tests/{test_sales_api,test_edit_catalogs,test_commerce_browser}.py`, `scripts/{seed_demo_data,seed_hotel_demo_data,seed_fake_sales_products}.py`, `.gitignore` y documentación. |
| Validación humana | |
| Limitaciones | PEN-36 (pruebas de navegador sin plan). |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Sincronización 3 — `chore/sincronizar-prototipo-3`

| Campo | Contenido |
|---|---|
| Uso realizado | Revisión de los PR #32 a #40 del prototipo; aplicación commit por commit conservando autor y fecha; resolución de conflictos en `middleware.py` (sesión que se renueva junto con Mercado Pago y planes), `routes.tsx`, `dataService.ts`, `subscriptions.py`, `Layout.tsx`, `SessionGuards.tsx`, la CI y tres pruebas; renumeración de la migración de sesión a 016; adaptación de pruebas a «sin plan gratis» y a PostgreSQL; regeneración del esquema de PostgreSQL desde el oficial; ADR-005; documentación. |
| Autoría | Frank Junior Benítez Mosquera; el menú de Suscripción es de Miguel Ángel Castilla Bedoya (commit con su autoría). El commit de cuentas figura en el prototipo con autor «Claude»: se escribió con asistencia de IA en una sesión de Frank y aquí queda a su nombre, con el uso de IA declarado en este archivo. |
| Partes afectadas | Backend: `core/{middleware,security,db,config,pg}.py`, `main.py`, `migrations.py`, `routers/{auth,business,platform,sales,commerce,orders,suppliers,inventory_reports}.py`, `services/{subscriptions,inventory}.py`, `schemas.py`, migración 016, `database/postgres/schema.sql`, `scripts/generate_postgres_schema.py`, `scripts/seed_demo_data.py` y pruebas. Frontend: cuentas, sesión, términos, POS sin conexión, tutorial, apariencia, escáner y retiro de `desktop.ts`. CI y documentación. |
| Validación humana | |
| Limitaciones | PEN-37 a PEN-40. |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Pasarela completa — `feat/pasarela-completa`

| Campo | Contenido |
|---|---|
| Uso realizado | Revisión de la pasarela, reproducción de fallos de cobro, diseño e implementación con Claude de gracia, cancelación, reembolsos, conciliación y correos, con sus pruebas, pantallas y documentación. |
| Autoría | Frank Junior Benítez Mosquera, con asistencia de IA (Claude). |
| Partes afectadas | `services/{subscriptions,subscription_billing,billing_emails,mercadopago}.py`, `routers/subscriptions.py`, `core/{plans,middleware,config}.py`, `main.py`, migración 018; pantallas de suscripción, pago y plataforma. |
| Validación humana | |
| Limitaciones | PEN-44. |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Sincronización 4 — `chore/sincronizar-prototipo-4`

| Campo | Contenido |
|---|---|
| Uso realizado | Revisión de los PR #41 a #48 del prototipo; aplicación commit por commit conservando autor y fecha; resolución de conflictos en `vite.config.ts`, `package.json` y el lockfile (editado a mano y validado con `npm ci`), `LandingPage.tsx`, `Subscription.tsx` y su prueba, `dataService.ts`, `Layout.tsx`, `middleware.py` y `Products.tsx`; renumeración de la migración de operaciones reenviadas a 017 y regeneración del esquema de PostgreSQL; adaptación de pruebas a «sin plan gratis»; verificación de la app compilada con el servidor encendido y apagado; documentación. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | Backend: `core/middleware.py`, `main.py`, routers de empleados, alertas, compras y reportes, migración 017, `database/postgres/schema.sql` y pruebas. Frontend: `vite.config.ts`, servicio de la app sin conexión (`sw.js`), cola de operaciones, lecturas guardadas, instalar la app, elegir plan, menú móvil y Mi cuenta. Dependencias y documentación. |
| Validación humana | |
| Limitaciones | PEN-09 (vulnerabilidades de desarrollo), PEN-37 y PEN-41. |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Etapa 12, parte 1 — `docs/cierre`

| Campo | Contenido |
|---|---|
| Uso realizado | Inventario de lo que faltaba del prototipo para el cierre; lectura y copia de los lanzadores `.bat` y `.sh`, con el ajuste del lanzador LAN (sin emuladores de Firebase, PEN-32); escritura de `scripts/export_openapi.py` y del paso de la CI; redacción del README, de `docs/api/README.md` (con los códigos de error revisados en el backend), de ADR-006 a partir del texto de Frank en la rama `docs/adr-005-web-android-postgres` y de ADR-007 a partir del código de suscripciones; prueba de los lanzadores; documentación. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | Lanzadores en la raíz, `.gitattributes`, `scripts/export_openapi.py`, `docs/api/`, `.github/workflows/ci.yml`, `README.md`, `docs/adr/` y documentación. |
| Validación humana | |
| Limitaciones | La 1.0.0, las mediciones de RNF y la matriz de evidencias completa quedan para la parte 2, después de la Sincronización 5. |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Sincronización 5 — seis ramas (`fix/tutorial-e-instalar`, `feat/lector-*`)

| Campo | Contenido |
|---|---|
| Uso realizado | Revisión de los PR #49 y #50 del prototipo; división en seis ramas encadenadas; aplicación commit por commit conservando autor y fecha y quitando del mensaje las líneas de coautoría; resolución del conflicto en `Products.tsx`; exclusión de la especificación en `docs/superpowers/`; comprobación de que `lector-bluetooth/` es idéntico al prototipo y de la huella de `core-3.5.3.jar` contra Maven Central; pruebas en cada rama; documentación. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | Backend: `routers/count_reviews.py` y `tests/test_operations.py`. Frontend: lector (`scanCode`, `useScannerKeys`, `ScanField`, `ScanStatus`), etiquetas (`barcodeLabel`, `printLabels`, `LabelsDialog`), caja, restaurante, bodega, hotel, servicios, nueva venta, devoluciones, productos, tutorial, Mi cuenta y Configuración. `lector-bluetooth/` (sin mezclar). Documentación. |
| Validación humana | |
| Limitaciones | PEN-29 y PEN-45. |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Etapa 12, parte 2 — `docs/cierre-1.0.0` (versión 1.0.0)

| Campo | Contenido |
|---|---|
| Uso realizado | Mezcla de `main` en las ramas pendientes; mediciones de RNF con Claude en el navegador integrado y en Edge con Playwright (tiempos de las vistas, lector simulado, anchos de 320 px y 4K, revisión básica de accesibilidad); `aria-label` en tres campos; actualización de la matriz de evidencias (números de PR, estados, EV-054 repetido), del backlog, del plan de etapas, del sprint R5, de pendientes (PEN-44 repetido, PEN-22 ya resuelto) y de las atribuciones; CHANGELOG 1.0.0 con las secciones repetidas unidas; versión 1.0.0 en `package.json`. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | `src/app/pages/{POS,Products}.tsx`, `package.json`, `package-lock.json` (solo la versión), `CHANGELOG.md`, `ATTRIBUTIONS.md`, `docs/testing/mediciones-rnf-1.0.0.md` y documentación. |
| Validación humana | |
| Limitaciones | PEN-17 y PEN-46. |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Arreglos del recorrido — cinco ramas `fix/` y `docs/arreglos-del-recorrido`

| Campo | Contenido |
|---|---|
| Uso realizado | Lectura de los seis commits del PR #52 del prototipo; división en cinco ramas por tema sobre `main`; aplicación conservando autor y fecha y quitando del mensaje las líneas de coautoría; resolución de conflictos en `LandingPage.tsx`, `Downloads.tsx` y `Subscription.tsx` (se conserva lo del oficial y solo se agrega `grid-cols-1`); exclusión del aviso corto de la prueba gratis, que es del PR #51 del prototipo; pruebas y build con las cinco ramas juntas; documentación. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | Backend: `services/inventory.py` y `tests/test_inventory_locations.py`. Frontend: 49 pantallas (clases de diseño), agenda de servicios, bodega, POS, hotel y `ui/dialog.tsx`. Documentación. |
| Validación humana | |
| Limitaciones | No se revisaron en un celular real; RNF-10 sigue parcial (PEN-46). |
| Responsabilidad | Frank Junior Benítez Mosquera |

### Port de los PR #53, #54 y #55 del prototipo — ramas `fix/flujos-pendientes`, `feat/qr-afiche`, `feat/mesero-movil` y `docs/ports-flujos-qr-mesero`

| Campo | Contenido |
|---|---|
| Uso realizado | Lectura de los 13 commits de los PR #53, #54 y #55 del prototipo; aplicación por rama conservando autor y fecha y quitando del mensaje las líneas de coautoría; renumeración de las migraciones 015 y 016 del prototipo a 019 y 020 (la 015 está reservada para el PR #10); esquema de PostgreSQL y contrato OpenAPI regenerados con sus scripts; resolución de conflictos en `main.py`, `routes.tsx`, `UsersRoles.tsx` y la prueba de aislamiento conservando lo del oficial; ajuste de la prueba de traslados para activar un plan (ADR-007); exclusión de `docs/superpowers/`; pruebas con las tres ramas juntas; documentación. |
| Autoría | Frank Junior Benítez Mosquera. |
| Partes afectadas | Backend: routers `qr_links`, `restaurant_staff`, `business` e `inventory_transfers`, `services/inventory.py`, `core/middleware.py`, `core/security.py`, `schemas.py`, migraciones 019 y 020, `database/postgres/schema.sql` y sus pruebas. Frontend: Plataforma (QR), `/qr/:code`, pantalla de mesero, Usuarios y roles, personal y ajustes del restaurante. `docs/api/openapi.json`. Documentación. |
| Validación humana | |
| Limitaciones | La pantalla de mesero no se probó en un celular real en el oficial. El primer CI del PR #43 falló porque el contrato OpenAPI no estaba regenerado; se corrigió en la misma rama. |
| Responsabilidad | Frank Junior Benítez Mosquera |
