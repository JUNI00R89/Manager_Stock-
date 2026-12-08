# Plan de etapas

El repositorio oficial se construye por etapas a partir del prototipo
funcional, llevando solo lo que está sólido (funciona y tiene pruebas, o se
verifica arrancando la app). Cada etapa es una rama y un pull request hacia
`main`.

El orden se ajustó después de analizar las dependencias del prototipo:

- **Suscripciones** sube a la etapa 4: el negocio y el catálogo usan los
  límites del plan (`services/subscriptions.py`) y casi todas las pruebas
  consultan `/api/subscription`.
- **Plataforma y soporte** pasa a su propia etapa (11): `test_sales_api.py`
  recorre todos los módulos y solo puede pasar al final.
- `backend/main.py`, `src/app/routes.tsx`, el menú de `Layout.tsx` y
  `permissions.ts` crecen en cada etapa con las líneas del módulo que entra,
  para que cada commit compile.

> **Modo temporal (desde 2026-11-13):** mientras no estén los colaboradores,
> Frank abre y mezcla todos los PR desde su cuenta. Las columnas "Abre el PR"
> y "Revisa" indican el responsable del módulo, que valida el trabajo y queda
> nombrado en el comentario de autorrevisión del PR (ver `CONTRIBUTING.md`).

| Etapa | Rama | Contenido | Abre el PR | Revisa | Depende de | Estado |
|---|---|---|---|---|---|---|
| 0 | `chore/base-repo` | Repositorio, configuración base, licencia, CHANGELOG, CONTRIBUTING, SECURITY, CODEOWNERS, plantillas, `docs/`, ADR-001 y ADR-002 | Frank | Fabián | — | Cerrada (PR #1) |
| 1 | `ci/pipeline` | GitHub Actions: `npm ci`, `npm test`, `npm run build`, `pip install`, `pytest`, `npm audit`, `pip-audit` | Fabián | Frank | 0 | Cerrada (PR #2) |
| 2 | `feat/backend-nucleo` | Esquema de BD, configuración, seguridad, sesiones, middleware de permisos, límites de intentos, CORS; routers auth, negocio, sistema y soporte; script de SUPERADMIN y respaldo; pruebas de autenticación, negocio y soporte | Frank | Fabián | 1 | Cerrada (PR #3) |
| 3 | `feat/frontend-base` | Shell, layout, componentes `ui`, contextos, permisos, servicio de datos, login, registro, configuración del negocio, usuarios y roles, bitácora, suspensión y soporte, landing, dashboard | Miguel | Frank | 2 | Cerrada (PR #4) |
| 4 | `feat/suscripciones` | Planes, límites, pagos verificados y página de suscripción + pruebas | Fabián | Frank | 2, 3 | Cerrada (PR #5) |
| 4b | `chore/sincronizar-prototipo` | Traer al oficial las correcciones del prototipo (PR #9 a #16) en lo ya portado: backend, migraciones numeradas (ADR-004), respaldos automáticos, Prettier, frontend base, PWA, CI con formato y tipos; informe de hallazgos | Frank | Fabián | 4 | Cerrada (PR #7) |
| 5 | `feat/catalogo` | Productos, categorías, imágenes, importar Excel, SKU automático + pruebas | Frank | Miguel | 4 | Cerrada (PR #9) |
| 6 | `feat/ventas-caja` | Ventas, POS, caja, checkout, dashboard, reportes y alertas + pruebas | Fabián | Miguel | 5 | Cerrada (PR #12) |
| 7 | `feat/inventario-bodega` | Inventario, bodega, movimientos, proveedores, órdenes de compra, conteos y traslados + pruebas | Frank | Fabián | 5 | Cerrada (PR #13) |
| 8 | `feat/restaurante` | Pedidos, mesas, recetas, cocina, mesero; Firebase solo para pedidos (reglas, funciones y emuladores) + pruebas | Miguel | Fabián | 6 | Cerrada (PR #17 y #18; Firebase aplazado, PEN-32) |
| 9 | `feat/hotel` | Habitaciones, reservas, cargos, abonos, devoluciones, limpieza, ingresos + pruebas | Miguel | Frank | 6, 8 | Cerrada (PR #19) |
| 10 | `feat/servicios-citas` | Servicios, profesionales y citas + pruebas | Miguel | Fabián | 6 | Cerrada (PR #20) |
| 11 | `feat/plataforma` | Administración global (SUPERADMIN), soporte de plataforma, prueba de integración completa, datos de demostración | Fabián | Frank | 2–10 | Cerrada (PR #22, #23 y #24) |
| 12 | `docs/cierre` | `openapi.json` + script, README completo, ADR pendientes, 1.0.0 en CHANGELOG, matriz de evidencias completa, lanzadores de Windows | Frank | Miguel | 11 | Cerrada en dos partes: PR #28 y `docs/cierre-1.0.0` (versión 1.0.0) |

**Etapa 7 (23/11/2026):** rama `feat/inventario-bodega` subida, sobre
`feat/ventas-caja`; su PR se abre cuando se mezcle la etapa 6. Incluye la
corrección del Resumen de bodega del prototipo (`8e53cef`). Se propone que
`scripts/test_permissions.cjs` entre en la etapa 11 junto con
`test_sale_metrics.cjs`, porque casi todos sus casos son de hotel, restaurante
y servicios.

## Módulos nuevos del prototipo (13–16 nov.)

Se reparten en las etapas que ya existen:

| Módulo | Etapa |
|---|---|
| Clientes, facturación (preparación fiscal), devoluciones, carritos guardados, billetes rápidos y pagos locales (Nequi, Daviplata, Bre-B) | 6 (ventas y caja) |
| Revisión y aprobación de conteos físicos; edición de proveedores | 7 (inventario y bodega) |
| Pantalla «Hoy» del hotel; edición de habitaciones | 9 (hotel) |
| Agenda de profesionales, cobro de citas y edición de servicios y profesionales | 10 (servicios y citas) |
| Scripts `.sh` para Linux | 12 (cierre): entregados en la parte 1 |

## Decisiones abiertas

| Tema | Etapa afectada | Estado |
|---|---|---|
| Importar Excel y SKU automático estaban en ramas sin mezclar del prototipo | 5 | Resuelta: se mezclaron en el prototipo (PR #12); se portan desde `main` |
| Modo escritorio en `dataService.ts`, `Layout.tsx` y `Login.tsx`: retirarlo o portarlo sin el seed | 3 | Resuelta: se retiró en la Sincronización 3 (cierra PEN-16) |
| `Dashboard` depende de productos, ventas y hotel: portarlo en la etapa 3 o en la 6 | 3, 6 | Decidida: etapa 3 (PEN-14) |
| Página `/design-preview` | 3 | Decidida: no se porta |
| Lockfile de Python (PEN-01) | 1 | Por decidir |
| Usuario de GitHub de Miguel para `CODEOWNERS` | 0 | Resuelta: `@Macabe-ai` |

## Fuera del repositorio oficial

App de escritorio (`electron/`, `desktop-seed.json`), sobras de Figma Make,
documentos de formulación del proyecto (`docs_Ms/`), bitácoras e informes de
análisis del prototipo, bases de datos, builds y dependencias instaladas.

## PR fuera de las etapas

| PR / rama | Contenido | Abre | Revisa |
|---|---|---|---|
| `docs/sprints` | Backlog con trazabilidad, sprints R1–R5 y roles de PR | Frank | Fabián |
| `feat/solicitud-plantilla-a-medida` (PR #10) | Solicitud de plantillas a medida (propuesta de Fabián); queda para la versión 1.1 | Fabián | Frank (decisión de producto) |

En la etapa 6 cada parte la aprueba alguien que no la escribió: Miguel revisa
el backend, los clientes y la facturación de Fabián, y Frank aprueba el punto
de venta de Miguel.

Reglas de quién sube, abre, revisa y mezcla: `CONTRIBUTING.md`, sección
«Quién escribe, sube, abre, revisa y mezcla».

## Sincronización 2 con el prototipo (29/11/2026)

Rama `chore/sincronizar-prototipo-2`, sobre `main` después de Mercado Pago
(#15): trae los PR #17 a #30 del prototipo para todo lo ya portado (etapas 0
a 7). Abre Frank, revisa Fabián (backend, seguridad y CI). Restaurante,
hotel y servicios reciben sus cambios en sus propias etapas; Android, el
escritorio conectado y el despliegue del prototipo quedan por decidir
(PEN-29).

## Sincronización 3 con el prototipo (03/12/2026)

Rama `chore/sincronizar-prototipo-3`, sobre `main` después del restaurante
(#18): trae los PR #32 a #40 del prototipo, commit por commit y con su autor.

| Cambio | Autor en el prototipo | Ajuste en el oficial |
|---|---|---|
| «Suscripción» en el menú del propietario | Miguel | Ninguno |
| Escáner con ZXing incluido en la app | Frank | En el lockfile solo entran los paquetes de ZXing |
| Contraseñas seguras, sesión que se renueva, «mantener sesión» y términos | Frank (con IA) | Migración renumerada a **016**; la prueba activa un plan |
| Retiro del modo escritorio | Frank | Cierra PEN-16; README y `package.json` del oficial no cambian |
| PostgreSQL en producción (ADR-005) | Frank | Esquema generado desde el oficial (Mercado Pago, 016); trabajo nuevo en la CI |
| POS sin conexión, configuración guardada, tutorial, comprobante, punto de conexión, paletas | Frank | Sin conflictos de fondo (PEN-37) |

No se traen la web sin internet (`feat/web-sin-internet`, sin mezclar en el
prototipo) ni el mesero móvil (solo especificación).

## Sincronización 4 con el prototipo (05/12/2026)

Rama `chore/sincronizar-prototipo-4`, sobre `main` después de la
Sincronización 3 (#25): trae los PR #41 a #48 del prototipo, commit por
commit. Todos son de Frank.

| Cambio | Ajuste en el oficial |
|---|---|
| Web que abre sin internet e instalable | En `vite.config.ts` solo entra el plugin `offlineShell()` |
| Limpieza de código, Firebase bajo demanda, menú móvil, Mi cuenta | Ninguno |
| Dependencias seguras | Lockfile editado a mano (npm 11 lo poda); producción queda en 0 (PEN-09) |
| Aislamiento entre negocios | Ninguno; la prueba también recorre las rutas de Mercado Pago |
| Elegir plan desde el inicio | Se conservan las tarjetas de planes del oficial; la prueba se reescribe para «sin plan gratis» y la pasarela propia |
| Pantallas y operaciones sin conexión | Migración renumerada a **017**; esquema de PostgreSQL regenerado; la prueba activa un plan (PEN-37, PEN-41) |
| Empleados por negocio, alertas, compras y reportes | Imports combinados con planes y Mercado Pago |

## Etapa 12: cierre en dos partes (06/12/2026)

La etapa 12 se divide para que la historia quede en orden: lo que en el
prototipo es anterior a sus PR #49 y #50 entra primero.

| Parte | Rama | Contenido | Estado |
|---|---|---|---|
| 1 | `docs/cierre` | Lanzadores de Windows y `.sh`, `openapi.json` y su script, README completo, ADR-006 y ADR-007, limpieza de pendientes | Mezclada (PR #28) |
| — | Sincronización 5 | PR #49 (tutorial) y #50 (lector de códigos en toda la app) del prototipo; la app Android y el lector Bluetooth según ADR-006 | Mezclada (PR #29 a #31); el lector Bluetooth entra con la parte 2 y `android/` queda fuera (PEN-29) |
| 2 | `docs/cierre-1.0.0` | `openapi.json` comprobado, mediciones de RNF (`docs/testing/mediciones-rnf-1.0.0.md`), matriz de evidencias completa, 1.0.0 en el CHANGELOG y en `package.json`; incluye `docs/sincronizar-prototipo-5` y `feat/lector-bluetooth-android`. La etiqueta `v1.0.0` se pone en `main` después de mezclar | Lista para PR (08/12/2026) |

El prototipo no tiene `openapi.json`: el script `scripts/export_openapi.py` se
escribió en el oficial, como pedía el plan.

**Versión 1.0.0 (08/12/2026).** Entran la Sincronización 5 y el lector
Bluetooth; la plantilla a medida de Fabián (PR #10) queda para la 1.1. Orden
de mezcla: `docs/sincronizar-prototipo-5`, `feat/lector-bluetooth-android` y
`docs/cierre-1.0.0`; después se crea la etiqueta `v1.0.0` sobre `main`.

## Sincronización 5 con el prototipo (07/12/2026)

Trae los PR #49 y #50 del prototipo, commit por commit, en seis ramas
pequeñas sobre `main` en lugar de una sola. Todos los commits son de Frank.

| Rama | Contenido | PR del oficial |
|---|---|---|
| `fix/tutorial-e-instalar` | Globo del tutorial dentro de la pantalla, repetir desde el inicio, instalar en Configuración | #31 |
| `feat/lector-en-ventas` | Aviso de cada lectura en la caja y el restaurante | #29 |
| `feat/etiquetas-de-codigo` | Imprimir etiquetas; tolerancia al Bluetooth y EAN-13 leído como UPC-A | #29 |
| `feat/lector-en-bodega` | Escaneo en entradas, salidas, conteos, ajustes, traslados y recepción de órdenes | #29 |
| `feat/lector-en-negocios` | Escaneo en hotel, servicios, nueva venta, devoluciones y productos | #30 |
| `feat/lector-bluetooth-android` | App Android que actúa como lector Bluetooth (`lector-bluetooth/`) | Entra con la etapa 12, parte 2 (PEN-45) |

El PR #29 se abrió desde `feat/lector-en-bodega`, que contenía las dos ramas
anteriores, así que trajo las tres juntas.

| Cambio | Ajuste en el oficial |
|---|---|
| Botón «Etiquetas» en Productos | Conflicto en `Products.tsx`: se conserva la importación bloqueada por plan del oficial y el botón del prototipo va antes de ella, en las dos vistas |
| Escaneo en conteos con revisión | `count_reviews.py` devuelve `barcode`; `test_operations.py` lo comprueba |
| Especificación de diseño del lector | No se porta (`docs/superpowers/` queda fuera del oficial) |

## Sprints y requisitos

Las etapas se agrupan en los sprints del repositorio oficial (R1 a R5, ver
[`docs/sprints/`](sprints/README.md)). Qué RF, RNF y épicas cubre cada etapa
está en [`docs/backlog.md`](backlog.md).

| Sprint | Etapas |
|---|---|
| R1 — Base y núcleo | 0, 1, 2, 3, 4, 4b |
| R2 — Catálogo y ventas | 5, 6 |
| R3 — Inventario y restaurante | 7, 8 |
| R4 — Hotel y servicios | 9, 10 |
| R5 — Plataforma y cierre | 11, 12 |
