# Informe de hallazgos de seguridad y calidad

| Campo | Contenido |
|---|---|
| Fecha del análisis | 15 de noviembre de 2026 |
| Objeto | Prototipo de Manager Stock (rama `main` de ese día) |
| Tipo | Análisis estático de código y ejecución de las comprobaciones existentes |
| Responsable del seguimiento | Fabián Marín Montoya (calidad y seguridad) |
| Herramienta de apoyo | Claude Code (ver `docs/declaracion-ia.md`) |

## Alcance y método

Se revisaron arquitectura, autenticación, autorización, ventas, caja, catálogo
y modo escritorio. Los escenarios se dedujeron leyendo el código: no se
lanzaron ataques ni se tocó ninguna base con datos reales. Durante el análisis
no se modificó la aplicación; las correcciones se hicieron después, en ramas
y pull requests del prototipo.

Severidad: **P1** permite saltarse una regla de seguridad o de dinero;
**P2** produce un resultado incorrecto o inconsistente sin saltarse permisos.

## Resumen y estado

| # | Severidad | Hallazgo | Corrección en el prototipo | Llega al repositorio oficial |
|---|---|---|---|---|
| 1 | P1 | Editar un producto permitía ajustar su existencia solo con `catalog.edit` | PR #14 | Incluido en la etapa 5, con `test_catalog_stock_permission.py` |
| 2 | P1 | El cobro de varias citas a la vez omitía los permisos del cobro individual | PR #14 | Lógica incluida en la etapa 6; su prueba de regresión (con citas) llega en la etapa 10 |
| 3 | P1 | Repetir la clave idempotente de una venta con otros datos devolvía la venta anterior | PR #14 (migración 007) | Incluido en la etapa 6, con `test_sales_review_findings.py` |
| 4 | P2 | Anular una venta de un turno cerrado no registraba la salida en el turno actual | PR #14 | Incluido en la etapa 6, con `test_sales_review_findings.py` |
| 5 | P2 | En modo escritorio, una cuenta desactivada podía volver a entrar | PR #15 | Incluido en la sincronización (`desktop.ts`, `desktopAccounts.test.ts`) |
| 6 | P2 | En modo escritorio, los roles personalizados no se guardaban en el usuario | PR #15 | Incluido en la sincronización |

## Detalle de los hallazgos

### 1. [P1] El permiso de edición de catálogo permitía ajustar inventario

`PUT /api/products/{id}` aplicaba la diferencia de existencia con movimientos
de ajuste sin exigir `inventory.adjust`. Un rol con solo `catalog.edit` podía
saltarse la separación entre catálogo y control de existencias.

- **Corrección:** cambiar la existencia exige `inventory.adjust`.
- **Prueba de regresión:** un rol con `catalog.view` y `catalog.edit` puede
  renombrar, pero cambiar la existencia responde 403 sin movimientos.

### 2. [P1] El cobro plural de citas omitía permisos

El cobro con `appointmentId` exigía `services.manage`, `cash.manage` y turno
propio; el cobro con `appointmentIds` solo revisaba negocio y estado. Un
usuario con `sales.create` podía cobrar citas por esa vía, incluso sin turno
y sin el módulo de servicios habilitado.

- **Corrección:** ambos caminos comprueban permisos, módulo y turno antes de
  resolver las citas.
- **Prueba de regresión:** un rol con solo `sales.create` intenta cobrar con
  `appointmentIds` y pago con tarjeta; debe responder 403.

### 3. [P1] Reutilizar una clave de venta devolvía otra operación

La búsqueda idempotente no comparaba el contenido de la solicitud ni el
usuario: repetir la clave con otra canasta devolvía la venta anterior como si
se hubiera cobrado, y otro cajero podía obtener el detalle de una venta ajena.

- **Corrección:** la venta guarda una huella del contenido (`request_hash`,
  migración 007) y el usuario; una diferencia responde 409.
- **Prueba de regresión:** repetir la clave con otros productos y desde otro
  cajero.

### 4. [P2] La anulación no registraba la devolución en el turno actual

Anular restauraba inventario, pero no exigía turno ni dejaba salida de dinero.
Con la caja original ya cerrada, el reembolso no aparecía en ningún turno.

- **Corrección:** no se anulan ventas de turnos cerrados; se usa el flujo de
  devoluciones desde el turno actual.

### 5. [P2] Modo escritorio: cuentas desactivadas que volvían a entrar

El inicio de sesión local no aplicaba el estado guardado por la
administración. Es un fallo funcional de la demostración: el modo local no
protege frente a quien tiene acceso al almacenamiento del equipo.

- **Corrección:** un solo estado de cuenta para login, sesión y listados.

### 6. [P2] Modo escritorio: roles personalizados que no se guardaban

Crear o editar un usuario devolvía el rol personalizado sin guardarlo; al
recargar, el acceso volvía al rol base.

- **Corrección:** el rol se guarda y sus permisos se resuelven al iniciar
  sesión.

## Fortalezas observadas

- Sesiones con token aleatorio guardado como hash; contraseñas con PBKDF2 y
  sal por usuario.
- Identidad por petición (`ContextVar`) y consultas filtradas por negocio.
- Transacciones de escritura en ventas y devoluciones; precios y costos
  históricos conservados.
- Pruebas de integración con bases temporales y pruebas unitarias de frontend.

## Falencias de mantenimiento

| Falencia | Estado en el repositorio oficial |
|---|---|
| Lógica de negocio duplicada entre la API y el modo escritorio (origen de los hallazgos 5 y 6) | Cerrada: el modo escritorio se retiró en la Sincronización 3 (PEN-16) |
| Reglas distintas para el cobro individual y plural de citas en el mismo endpoint | Etapa 10: ambos caminos comprueban permisos, módulo y turno; lo prueba `test_revision_tecnica.py` (EV-043) |
| El build de Vite no comprueba tipos | Cerrada: script `npm run typecheck` y paso en el CI (sincronización) |
| Documentación con estados antiguos y nuevos mezclados | El repositorio oficial documenta el estado por etapa (`docs/plan-etapas.md`) |

## Validación del prototipo el día del análisis

- `npx tsc --noEmit`: sin errores.
- Frontend: 22 archivos y 130 pruebas aprobadas.
- `npm run build`: aprobado, con advertencia de paquetes de más de 500 kB.
- Backend: 26 scripts aprobados y 3 pruebas de navegador omitidas.
- No se ejecutaron pruebas visuales ni de navegador.

## Orden de corrección seguido

Primero permisos de inventario, cobro de citas e idempotencia (P1); después
la conciliación de anulaciones y la consistencia de cuentas y roles locales
(P2), cada uno con su prueba de regresión.
