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
