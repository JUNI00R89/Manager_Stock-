# Sprint R1 — Base y núcleo

| Campo | Contenido |
|---|---|
| Fechas | 13 al 18 de noviembre de 2026 (primer commit `ca120a1` el 13/11; PR #8 mezclado el 18/11) |
| Estado | Cerrado |
| Objetivo | Repositorio gobernado según la guía ADSO, con CI, y el núcleo del producto funcionando: cuenta, negocio, usuarios y roles, panel, suscripciones. |

## Alcance

| Etapa | Contenido | PR | Abrió / Revisó |
|---|---|---|---|
| 0 | Base y gobierno del repositorio | #1 | Frank / (autorrevisión) |
| 1 | Integración continua | #2 | Frank / (autorrevisión) |
| 2 | Backend núcleo | #3 | Frank / (autorrevisión) |
| 3 | Frontend base | #4 | Frank / (autorrevisión) |
| 4 | Suscripciones | #5 | Frank / (autorrevisión) |
| — | Código de conducta y gobierno | #6 | Frank / (autorrevisión) |
| 4b | Sincronización con el prototipo | #7 | Frank / (autorrevisión) |
| — | Usuario de GitHub de Miguel | #8 | Frank / Miguel (revisor asignado) |

Del PR #1 al #7 todo se abrió desde la cuenta de Frank, porque Fabián y Miguel
aún no eran colaboradores (PEN-08).

**Épicas:** EP-01 (cuenta y planes), EP-02, EP-03 (dashboard), EP-13.
**RF:** RF-01, RF-02, RF-19, RF-20 — ver [backlog](../backlog.md).

## Incremento

- Registro, inicio de sesión, límites contra fuerza bruta y CORS (RF-01, RNF-06).
- Configuración inicial del negocio, dashboard, configuración, usuarios y
  roles personalizados, bitácora, suspensión y soporte (RF-02, RF-19, RF-20).
- Suscripciones con verificación manual de pagos.
- Migraciones numeradas, respaldos automáticos, Prettier y CI con formato,
  tipos, pruebas, build y auditoría de dependencias.
- Informe de hallazgos de seguridad del 15/11/2026.

**Evidencias:** EV-001 a EV-016.

## Métricas

- 50 commits sin contar merges, todos con Frank como autor. Del trabajo de
  Fabián en el prototipo que entró en este sprint queda registro en
  `docs/declaracion-ia.md` («Nota de autoría de las etapas 2 y 4»).
- Pruebas al cierre: 7 archivos de backend y 18 de frontend (118 pruebas).

## Lo que pasa al siguiente sprint

- PEN-18: revisión manual del asistente de configuración.
- PEN-09: vulnerabilidades heredadas de npm (rama `fix/dependencias`
  pendiente).

## Retrospectiva

*Por completar por el equipo.*

- ¿Qué salió bien?
- ¿Qué se puede mejorar?
- Acciones para el siguiente sprint:
