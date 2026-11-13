# Pruebas

Estrategia, comandos y resultados de las pruebas automatizadas y manuales.

| Suite | Comando | Ubicación |
|---|---|---|
| Backend (pytest) | `.venv\Scripts\python.exe -m pytest` | `backend/tests/` |
| Frontend (Vitest) | `npm test` | `src/**/*.test.ts(x)` |
| Build | `npm run build` | — |

## Integración continua

El workflow [`CI`](../../.github/workflows/ci.yml) corre en cada pull request
y en cada push a `main`, en Ubuntu con Node 24 y Python 3.13:

| Trabajo | Pasos | Bloquea el merge si falla |
|---|---|---|
| Frontend | `npm ci` → `npm test` → `npm run build` → `npm audit --omit=dev --audit-level=critical` | Sí |
| Frontend | `npm audit` completo (informe) | No |
| Backend | `pip install -r backend/requirements-dev.txt` → `pytest` → `pip-audit` | Sí |

Las pruebas de navegador (`*_browser.py`) y las de Firebase no corren en el CI
(ver `docs/pendientes.md`).

## Pruebas del backend por módulo

Cada `test_*.py` es un script que usa su propia base SQLite temporal;
`backend/tests/conftest.py` los ejecuta con pytest, cada uno en su proceso.

| Archivo | Cubre | Etapa |
|---|---|---|
| `test_auth_security.py` | Límites de login y registro, concurrencia, CORS, purga de sesiones | 2 |
| `test_business_core.py` | Configuración, dashboard, bitácora, empleados, roles, permisos, cambio de tipo, logout | 2 |
| `test_support_owner.py` | Negocio suspendido, caso y mensajes de soporte | 2 |
