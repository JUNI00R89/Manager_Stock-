# ADR-007: Sin plan gratis; un mes de prueba en el plan Emprendedor

| Campo | Contenido |
|---|---|
| Estado | Aceptado |
| Fecha | 2026-11-24 |
| Responsable | Frank Junior Benítez Mosquera |

## Contexto

El prototipo tenía un plan Gratis permanente con límites de productos y
usuarios. Al integrar los cobros con Mercado Pago había que decidir cómo prueba
la app un negocio nuevo sin regalar el servicio para siempre: un plan gratis
permanente atrae cuentas que nunca pagan, ocupa la base y obliga a mantener
límites especiales en cada función.

## Opciones consideradas

| Opción | Qué es | A favor | En contra |
|---|---|---|---|
| A. Plan Gratis permanente (prototipo) | Uso sin costo con límites | El cliente entra sin fricción | Cuentas que nunca pagan; límites que mantener en cada función |
| B. Prueba sin tarjeta | Un mes de cualquier plan sin pedir medio de pago | Muy poca fricción | Fácil de repetir con otro correo; al final casi nadie paga |
| **C. Sin plan gratis; prueba de un mes con tarjeta** | Sin plan, el negocio queda en solo lectura; el plan Emprendedor trae un mes gratis al suscribirse con tarjeta | La tarjeta queda validada y el cobro sigue solo; la prueba no se repite | Pedir la tarjeta al inicio espanta a algunos clientes |

## Decisión

Opción C:

- **Sin plan** (`none`), un negocio puede entrar, consultar su información y
  gestionar la suscripción, pero no registrar ventas ni movimientos: la API
  responde 402.
- Los planes son Emprendedor, Negocio y Empresarial. Cada función está ligada a
  un plan y la API la valida (402), no solo la interfaz.
- El plan **Emprendedor** incluye **30 días gratis** al suscribirse con tarjeta
  desde la pasarela propia: Mercado Pago valida la tarjeta ese día y hace el
  primer cobro a los 30 días.
- La prueba se da **una sola vez por negocio y por pagador**
  (`subscription_trials`): la misma cuenta de Mercado Pago no la repite en otro
  negocio, y no se da a quien ya tiene un plan vigente.
- El plan elegido en la página de inicio viaja al registro y a Suscripción, que
  ofrece activarlo (Sincronización 4).

## Consecuencias

**Beneficios**
- Cada negocio activo paga o está en un mes de prueba con el cobro programado.
- No hay un plan especial con límites propios que mantener.

**Costos y riesgos**
- Las pruebas automáticas deben activar un plan antes de operar
  (`backend/tests/plan_support.py`, PEN-30), y los datos de demostración
  activan el plan Empresarial (PEN-35).
- Las pruebas de navegador que registran negocios fallan con 402 si no activan
  un plan (PEN-36).
- Una operación hecha sin conexión cuando el plan vence entre tanto queda
  rechazada y marcada para revisión (PEN-37).

## Trazabilidad

- Commit `09521ad` (2026-11-24): suscripciones con Mercado Pago, sin plan gratis
  y funciones por plan; `587c55a`: pasarela propia con el mes de prueba.
- `backend/core/config.py` (`NO_PLAN`, `SUBSCRIPTION_PLANS`),
  `backend/services/subscriptions.py` (`trial_available`, `_grant_trial`),
  `docs/operations/suscripciones-mercadopago.md`.
- Pendientes relacionados: PEN-30, PEN-35, PEN-36, PEN-37.
