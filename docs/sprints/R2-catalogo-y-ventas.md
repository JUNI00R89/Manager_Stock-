# Sprint R2 — Catálogo y ventas

| Campo | Contenido |
|---|---|
| Fechas | Desde el 19 de noviembre de 2026 (en curso) |
| Estado | En curso |
| Objetivo | Vender: catálogo de productos y punto de venta con caja, clientes, devoluciones y pagos locales. |

## Alcance

| Etapa | Contenido | PR / rama | Abre / Revisa | Estado |
|---|---|---|---|---|
| 5 | Catálogo: productos, fotos, SKU automático e importar desde Excel | #9 | Frank / Miguel | Mezclado (19/11) |
| 6 | Ventas y caja, POS, clientes, devoluciones, pagos locales | `feat/ventas-caja` | Fabián / Miguel | Esperando PR |
| — | Solicitud de plantillas a medida (propuesta de Fabián) | `feat/solicitud-plantilla-a-medida` | Fabián / por definir | Sin mezclar por decisión del equipo |

**Épicas:** EP-03 (alertas), EP-04, EP-05, EP-06 (productos), EP-08.
**RF:** RF-03 a RF-08, RF-11 y RF-18 (parcial) — ver [backlog](../backlog.md).

## Autoría de los commits (sin contar merges)

| Rama | Frank | Fabián | Miguel |
|---|---|---|---|
| `feat/catalogo` (#9) | 6 | — | 1 (formulario de producto y recorte de fotos) |
| `feat/ventas-caja` | 5 | 4 (backend de ventas, caja, devoluciones, clientes y facturación, y sus pruebas) | 1 (punto de venta) |
| `feat/solicitud-plantilla-a-medida` | — | 1 | — |

## Incremento esperado al cierre

- Catálogo con SKU automático e importación desde Excel (hecho).
- Turnos de caja, ventas con descuentos y pagos mixtos, Nequi, Daviplata y
  Bre-B con referencia, devoluciones, POS con escáner, clientes y
  preparación de facturación.
- Hallazgos de seguridad #1, #3 y #4 corregidos con prueba.

**Evidencias:** EV-017 a EV-019 (en `main`); EV-020 a EV-023 (en la rama
`feat/ventas-caja`).

## Pendientes conocidos

- PEN-22: el escáner carga su librería desde un CDN.
- PEN-23: `commerce.py` y `returns.py` leen nombres de `backend/main.py`.
- El PR de ventas y la rama de Fabián chocan en `backend/main.py`; se
  resuelve al mezclar la segunda.

## Revisión del sprint

*Se completa al cerrar el sprint.*

## Retrospectiva

*Por completar por el equipo.*

- ¿Qué salió bien?
- ¿Qué se puede mejorar?
- Acciones para el siguiente sprint:
