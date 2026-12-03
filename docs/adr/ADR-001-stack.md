# ADR-001: FastAPI + SQLite en el backend y React/Vite en el frontend

| Campo | Contenido |
|---|---|
| Estado | Reemplazado parcialmente por [ADR-005](ADR-005-web-android-postgresql.md) (en producción la base es PostgreSQL; SQLite queda para desarrollo y pruebas) |
| Fecha | 2026-11-13 |
| Responsable | Frank Junior Benítez Mosquera |

## Contexto

Manager Stock es un SaaS de inventario, ventas y operación para negocios
pequeños en Colombia (tiendas, comidas, hoteles, servicios y bodegas). El
equipo es de tres personas en formación ADSO y necesita:

- una API con validación de datos y documentación automática del contrato;
- una base de datos sin servidor aparte, fácil de instalar y respaldar en el
  equipo de desarrollo y en demostraciones;
- una interfaz web responsiva que funcione en computador, tableta y celular;
- pruebas automatizadas en ambos lados.

El prototipo ya estaba construido con este stack y funciona.

## Opciones consideradas

1. **FastAPI + SQLite / React + Vite + TypeScript** (el del prototipo).
2. Django + PostgreSQL con plantillas del servidor.
3. Node.js (Express) + PostgreSQL / React.
4. Firebase completo (Firestore + Functions) sin backend propio.

## Decisión

Opción 1:

- **Backend:** Python 3.13, FastAPI, Pydantic y Uvicorn. Un router por
  módulo (`backend/routers/`), helpers de dominio en `backend/services/` y
  configuración, seguridad y middleware en `backend/core/`.
- **Base de datos:** SQLite (`backend/data/manager_stock.db`, configurable con
  `MANAGER_STOCK_DB`), con datos separados por negocio (`business_id`).
- **Frontend:** React 18, TypeScript, Vite 6, Tailwind CSS 4, componentes de
  shadcn/ui sobre Radix UI y React Router 7.
- **Pruebas:** pytest (con `TestClient` de FastAPI) y Vitest + Testing Library.

## Consecuencias

**Beneficios**
- FastAPI genera el contrato OpenAPI desde el código (etapa de cierre).
- SQLite no requiere servidor: clonar, instalar y ejecutar en minutos.
- Se reutiliza el prototipo probado en lugar de reescribirlo.

**Costos y riesgos**
- SQLite admite un solo escritor a la vez: no sirve para muchos negocios
  concurrentes en producción. Para el SaaS comercial habrá que migrar a
  PostgreSQL (se decidirá en un ADR futuro).
- Dos lenguajes (Python y TypeScript) exigen dos cadenas de herramientas en
  el CI.

## Trazabilidad

- Etapas 2 (backend núcleo) y 3 (frontend base) de `docs/plan-etapas.md`.
- Manifiestos: `package.json`, `package-lock.json`, `backend/requirements.txt`.
