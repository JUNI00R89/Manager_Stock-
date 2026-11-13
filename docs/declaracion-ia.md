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
