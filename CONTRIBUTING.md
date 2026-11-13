# Cómo contribuir a Manager Stock

Este documento fija las reglas de trabajo del equipo: ramas, commits, pull
requests, pruebas y revisión. Cualquier cambio a estas reglas entra por PR.
Al participar se acepta el [código de conducta](CODE_OF_CONDUCT.md).

## Equipo y roles

| Integrante | GitHub | Rol (guía ADSO) | Responsable de |
|---|---|---|---|
| Frank Junior Benítez Mosquera | [@JUNI00R89](https://github.com/JUNI00R89) | Líder técnico / dueño del repositorio | Estructura, backend núcleo, catálogo, inventario, cierre y release |
| Fabián Marín Montoya | [@FABIAN-00906](https://github.com/FABIAN-00906) | Responsable de calidad y seguridad | CI, pruebas, seguridad, ventas y caja, suscripciones, plataforma |
| Miguel Ángel Castilla Bedoya | [@Macabe-ai](https://github.com/Macabe-ai) | Representante del equipo / frontend | Shell del frontend, restaurante, hotel, servicios, manual de usuario |

Las rutas de cada responsable están en [`.github/CODEOWNERS`](.github/CODEOWNERS)
y el orden de construcción en [`docs/plan-etapas.md`](docs/plan-etapas.md).

## Ramas

- `main` es la única rama estable: solo recibe cambios por pull request
  aprobado y con el CI en verde. Nadie hace push directo.
- El repositorio es privado en una cuenta gratuita de GitHub, así que las
  reglas de protección de `main` (ruleset) **no se aplican**: estas normas se
  cumplen por disciplina del equipo (ver PEN-19 en `docs/pendientes.md`). En
  la configuración del repositorio solo se permite "Create a merge commit" y
  las ramas se borran al mezclar.
- Cada trabajo sale de `main` actualizado, en una rama con prefijo:

| Prefijo | Uso | Ejemplo |
|---|---|---|
| `feat/` | Funcionalidad nueva | `feat/catalogo` |
| `fix/` | Corrección | `fix/caja-cierre` |
| `docs/` | Documentación | `docs/cierre` |
| `test/` | Solo pruebas | `test/hotel-abonos` |
| `ci/` | Pipeline | `ci/pipeline` |
| `chore/` | Mantenimiento | `chore/base-repo` |
| `refactor/` | Cambio interno sin cambiar comportamiento | `refactor/dataservice` |

```bash
git checkout main
git pull
git checkout -b feat/<tema>
```

La decisión de no usar rama `dev` está en
[ADR-002](docs/adr/ADR-002-flujo-de-ramas.md).

## Commits

[Conventional Commits](https://www.conventionalcommits.org/es/) en español,
con alcance cuando aplique:

```
feat(catalogo): generar el SKU cuando viene vacío
fix(caja): no cerrar un turno con ventas pendientes
docs(readme): agregar pasos de instalación
test(hotel): cubrir abonos duplicados
ci: agregar auditoría de dependencias
chore(deps): actualizar lockfile
```

- Commits pequeños: cada uno compila y pasa sus pruebas por sí solo.
- Nunca se cambian fechas ni autores de commits.
- Nunca se versionan `.env` reales, bases de datos (`*.db`), `backend/data/`,
  llaves, tokens ni builds.

## Pruebas antes de cada commit

```powershell
# Backend (Windows): todas las pruebas o un archivo
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m pytest backend/tests/test_auth_security.py

# Frontend
npm test
npm run build
```

Si una prueba falla, no se hace commit: se corrige o se explica en el PR.

## Pull requests

1. Push de la rama y PR hacia `main` con la
   [plantilla](.github/pull_request_template.md) completa.
2. Al menos **1 aprobación** de otra persona (según `CODEOWNERS` y el plan
   de etapas) y CI en verde.
3. Quien abre el PR no lo aprueba. Lo mezcla quien abrió el PR, después de
   la aprobación.
4. Cada PR actualiza, si aplica: `CHANGELOG.md` ([Unreleased]),
   `docs/evidence/README.md`, ADR nuevos y `docs/declaracion-ia.md`.
5. Se mezcla con **"Create a merge commit"** (no squash), para conservar los
   commits pequeños y su trazabilidad, y luego se borra la rama.

### Modo temporal: una sola cuenta

Mientras Fabián y Miguel no estén como colaboradores, Frank (@JUNI00R89)
abre y mezcla todos los PR desde su cuenta. Para no perder las buenas
prácticas:

- Todo cambio sigue entrando por rama y PR; nunca push directo a `main`.
- Antes de mezclar se comprueba a mano que el CI esté en verde (pestaña
  *Checks*), porque GitHub no lo exige en este plan (PEN-19). La aprobación
  de otra persona tampoco es posible: GitHub no deja aprobar el PR propio.
- Antes de mezclar, Frank hace una autorrevisión en la pestaña *Files changed*
  y deja un comentario en el PR con: checklist de la plantilla revisada,
  comandos de prueba y resultado, y quién del equipo validó el módulo (el
  responsable según el plan de etapas), aunque no tenga cuenta en el repo.
- El responsable del módulo completa "Validación humana" en
  `docs/declaracion-ia.md` para que su participación quede registrada.
- Cuando entren los colaboradores se restablece la regla normal (1 aprobación
  de otra persona y revisión de CODEOWNERS) y se registra en el CHANGELOG.

## Definición de listo

- Criterios de aceptación cumplidos.
- Código revisado e integrado.
- Pruebas nuevas o actualizadas.
- Pipeline aprobado.
- Documentación afectada actualizada.
- Sin secretos ni datos sensibles.
- Evidencia enlazada en `docs/evidence/README.md`.
- Deuda o limitación registrada cuando aplique.

## Issues

Use las plantillas de `.github/ISSUE_TEMPLATE/`: historia/funcionalidad,
defecto o tarea técnica.

## Uso de IA

Todo uso de herramientas de IA se declara en
[`docs/declaracion-ia.md`](docs/declaracion-ia.md). El responsable del módulo
completa la validación humana y debe poder explicar el código en la
sustentación.
