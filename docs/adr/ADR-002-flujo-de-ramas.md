# ADR-002: Flujo de ramas con `main` protegida y ramas cortas por tema

| Campo | Contenido |
|---|---|
| Estado | Aceptado |
| Fecha | 2026-11-13 |
| Responsable | Frank Junior Benítez Mosquera |

## Contexto

La guía ADSO (§6.1) propone `main`, `dev`, `feature/*`, `fix/*`, `hotfix/*` y
`release/*`. El equipo es de tres personas, construye el repositorio por
etapas secuenciales y cada etapa se integra completa antes de empezar la
siguiente. El historial debe mostrar quién hizo y quién revisó cada parte.

## Opciones consideradas

1. **GitFlow completo** (`main` + `dev` + `release/*`): dos ramas largas que
   sincronizar y un PR extra por cada liberación.
2. **`main` protegida + ramas cortas por tema** (trunk-based con PR): cada
   rama sale de `main` y vuelve a `main` por PR aprobado y con CI en verde.
3. Commits directos a `main`: sin revisión ni trazabilidad. Descartada.

## Decisión

Opción 2:

- `main` es la rama estable y entregable. Protegida: PR obligatorio,
  1 aprobación y CI en verde (este último desde la etapa 1).
- Ramas con prefijo Conventional Commits: `feat/`, `fix/`, `docs/`, `test/`,
  `ci/`, `chore/`, `refactor/` (equivalen a `feature/*` y `fix/*` de la guía).
- Correcciones urgentes: `hotfix/*` desde `main`, con prueba de regresión.
- Cada liberación se marca con una etiqueta `v<versión>` sobre `main`
  (p. ej. `v1.0.0`), en lugar de una rama `release/*`.

## Consecuencias

**Beneficios**
- Un solo destino de integración: menos conflictos y menos PR repetidos.
- Cada etapa queda como un PR revisado, con autor y revisor visibles.
- La rama de entrega y la etiqueta final son directas: `main` y `v1.0.0`.

**Costos y riesgos**
- Sin `dev`, todo lo que entra a `main` debe estar terminado y probado;
  lo garantizan la revisión obligatoria y el CI.
- Si el equipo crece o se trabaja en paralelo en muchas ramas largas, se
  reevaluará con un ADR nuevo.

## Trazabilidad

- `CONTRIBUTING.md` (ramas, commits y PR).
- `docs/plan-etapas.md` (una rama por etapa).
- Guía ADSO §6.1 y §6.2.
