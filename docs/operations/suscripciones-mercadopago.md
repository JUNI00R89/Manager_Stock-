# Suscripciones con Mercado Pago

Guía para crear los planes en Mercado Pago, conectarlos con Manager Stock y
entender qué cambia en la app según el plan.

## 1. Modelo de planes

No hay plan gratis. Un negocio sin plan vigente queda en **"Sin plan" (solo
lectura)**: puede iniciar sesión, configurar el negocio, consultar su
información, escribir a soporte y pagar, pero la API rechaza con `402` cualquier
operación (ventas, productos, movimientos, usuarios…). Los datos nunca se borran.

| | Emprendedor | Negocio | Empresarial |
|---|---|---|---|
| Precio mensual | $39.900 | $79.900 | $149.900 |
| Prueba gratis | **1 mes** (una sola vez) | — | — |
| Usuarios (incluye propietario) | 3 | 10 | 25 |
| Productos activos | 1.000 | 5.000 | 20.000 |
| Punto de venta, ventas, caja, clientes, proveedores | ✔ | ✔ | ✔ |
| Inventario: entradas, salidas, mermas, ajustes, lotes, alertas | ✔ | ✔ | ✔ |
| Dashboard y reportes | ✔ | ✔ | ✔ |
| Roles personalizados | — | ✔ | ✔ |
| Importación masiva de productos (Excel) | — | ✔ | ✔ |
| Compras: órdenes, historial de precios, reabastecimiento | — | ✔ | ✔ |
| Traslados entre bodegas | — | — | ✔ |
| Conteos físicos con revisión | — | — | ✔ |
| Registro de actividad (auditoría) | — | — | ✔ |
| Soporte prioritario | — | — | ✔ |

Dónde se nota en la web:

- **Menú lateral**: Compras, Conteos, Traslados (y Actividad) muestran un
  candado si el plan no los incluye; al abrirlos aparece una tarjeta que dice
  desde qué plan están disponibles y un botón **Ver planes**.
- **Productos**: el botón «Importar desde Excel» muestra candado en Emprendedor.
- **Usuarios y roles**: «Crear rol» explica que los roles personalizados son
  desde Negocio.
- **Aviso superior**: «Tu negocio no tiene un plan activo» (solo lectura) o
  «Prueba gratis: quedan N días».
- **Límites**: al superar usuarios o productos del plan, la API responde con un
  mensaje que indica cambiar de plan.

La fuente de verdad es el backend (`backend/core/config.py` y
`backend/core/plans.py`); el frontend (`src/app/utils/plans.ts`) solo lo refleja.

## 1.1 Pasarela propia (recomendada)

El pago se hace **dentro de Manager Stock** (`/subscription/checkout`), con el
diseño y la URL de la app, usando los formularios seguros de Mercado Pago
(**Checkout Bricks**). Mercado Pago procesa todo: los datos de tarjeta y banco
van del navegador directo a Mercado Pago, en marcos seguros, y al backend solo
llega un token de un solo uso.

| Opción en la página de pago | Medios | Renovación |
|---|---|---|
| **Tarjeta** | Crédito y débito | Automática cada mes (suscripción `preapproval` creada por el backend). El **mes gratis** de Emprendedor solo existe aquí: Mercado Pago valida la tarjeta y el primer cobro es a los 30 días. |
| **PSE, Efecty y más** | PSE (todos los bancos; Nequi aparece como banco de PSE), Efecty y tarjeta | Pago de **un mes**, sin renovación automática. El cliente vuelve a pagar cada mes. |

- El **monto siempre lo pone el backend** según el plan. Lo que envíe el
  navegador se ignora.
- PSE redirige al banco y vuelve a `/subscription?pago=pendiente`. La
  activación llega por el webhook **Pagos**.
- Si la cuenta de Mercado Pago ya usó el mes gratis, esa suscripción se cancela
  y se le pide al cliente volver a ingresar la tarjeta, ahora sin prueba.
- Con esta opción **no hacen falta los planes ni los links del panel**
  (secciones 2 y 3): solo la Public Key, el Access Token, la clave de
  Webhooks y `MANAGER_STOCK_PUBLIC_URL` (ver `despliegue.md`).
- Para cobrar automáticamente a Nequi (no por PSE) habría que usar otra
  pasarela. Mercado Pago no lo ofrece.

Las secciones 2 y 3 (links del panel) quedan como alternativa si no se activa
la pasarela propia.

## 2. Crear los planes en Mercado Pago (alternativa con links)

En Mercado Pago → **Suscripciones → Crear plan** crea **4 planes**:

| Campo del formulario | Emprendedor (con prueba) | Emprendedor (sin prueba) | Negocio | Empresarial |
|---|---|---|---|---|
| Nombre del plan | Manager Stock · Emprendedor | Manager Stock · Emprendedor (renovación) | Manager Stock · Negocio | Manager Stock · Empresarial |
| Descripción | Hasta 3 usuarios y 1.000 productos. POS, inventario y reportes. | Igual que el anterior | Hasta 10 usuarios y 5.000 productos. Roles, importación Excel y compras. | Hasta 25 usuarios y 20.000 productos. Traslados, conteos y auditoría. |
| Precio de la suscripción | **Definido por mí** | Definido por mí | Definido por mí | Definido por mí |
| Monto | 39900 | 39900 | 79900 | 149900 |
| Frecuencia | Mensual | Mensual | Mensual | Mensual |
| Día de cobro | El día de la adhesión | El día de la adhesión | El día de la adhesión | El día de la adhesión |
| Duración | Ilimitada | Ilimitada | Ilimitada | Ilimitada |
| Período de prueba gratis | **Sí – 1 mes** | No | No | No |
| Código de referencia | MS-EMPRENDEDOR-TRIAL | MS-EMPRENDEDOR | MS-NEGOCIO | MS-EMPRESARIAL |
| Sitio de redireccionamiento | `https://<tu-dominio>/subscription` | igual | igual | igual |

Importante:

- Usa siempre **«Definido por mí»**. Con «Definido por el cliente» el cliente
  podría pagar $1.600: el backend lo rechaza porque el monto no coincide.
- El plan «Emprendedor (sin prueba)» es para negocios que ya usaron su mes
  gratis (por ejemplo, si cancelaron y vuelven). La app elige el link correcto.
- El sitio de redireccionamiento debe ser la página **/subscription** de la app:
  Mercado Pago vuelve con `?preapproval_id=...` y la app lo confirma con el
  backend.

Al crear cada plan, Mercado Pago entrega un link como
`https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=2c93808...`.

## 3. Configurar el backend

Variables de entorno del proceso de uvicorn (nunca en el código ni con prefijo
`VITE_`):

```bash
MANAGER_STOCK_PAYMENT_LINK_ENTREPRENEUR="https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=..."
MANAGER_STOCK_PAYMENT_LINK_ENTREPRENEUR_NO_TRIAL="https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=..."
MANAGER_STOCK_PAYMENT_LINK_BUSINESS="https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=..."
MANAGER_STOCK_PAYMENT_LINK_ENTERPRISE="https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=..."
MERCADOPAGO_ACCESS_TOKEN="APP_USR-..."          # Tus integraciones → Credenciales de producción
MERCADOPAGO_WEBHOOK_SECRET="..."                 # Tus integraciones → Webhooks → Clave secreta
```

En **Tus integraciones → Webhooks** configura la URL
`https://<tu-dominio>/api/webhooks/mercadopago` (modo producción) y marca los
eventos **Planes y suscripciones** (`subscription_preapproval`) y **Pagos
recurrentes** (`subscription_authorized_payment`).

Sin `MERCADOPAGO_ACCESS_TOKEN` y `MERCADOPAGO_WEBHOOK_SECRET` el webhook
responde `503` (falla cerrado) y los pagos se activan a mano desde la plataforma
(SUPERADMIN → registrar pago), como antes.

## 4. Flujo de pago

1. El propietario pulsa **Empezar mes gratis / Suscribirme** en *Planes*.
2. El backend registra la solicitud y crea un **intento de pago** con un id
   aleatorio (`CHK...`, vence en 48 h). Devuelve el link del plan con
   `external_reference=CHK...` (no revela el id del negocio).
3. El cliente paga en Mercado Pago (los datos de tarjeta nunca pasan por
   Manager Stock).
4. La activación llega por dos caminos independientes, ambos verificados contra
   la API de Mercado Pago:
   - **Webhook** firmado → el backend consulta `GET /preapproval/{id}` o
     `GET /authorized_payments/{id}`.
   - **Retorno** a `/subscription?preapproval_id=...` → el propietario
     autenticado pide confirmar; el backend consulta la API, exige un intento de
     pago vigente del mismo plan y que la suscripción no pertenezca a otro negocio.
5. Emprendedor con prueba: al quedar la suscripción `authorized` se activan 30
   días de prueba. Planes sin prueba: se activan con el **primer cobro aprobado**.
6. Cada cobro mensual aprobado suma un mes calendario (desde el vencimiento si
   se paga a tiempo o en los días de gracia). La referencia `MP-PAY-<id>` es única: el mismo cobro nunca suma dos veces.
7. Al cambiar de plan, cuando el nuevo se activa, el backend **cancela la
   suscripción anterior** en Mercado Pago para no cobrar dos veces.
8. Si el cliente cancela en Mercado Pago, conserva lo ya pagado y al vencer
   queda en solo lectura.

Suscripciones que no se pudieron asociar a un negocio (por ejemplo, Mercado
Pago no devolvió el `external_reference` y el cliente no volvió a la app) quedan
en `GET /api/platform/subscriptions/unlinked`; SUPERADMIN las asocia con
`PATCH /api/platform/subscriptions/{negocio}` y
`{"action": "link_mercadopago", "preapprovalId": "..."}`.

## 4.1 Administrar la suscripción

| Situación | Qué pasa |
|---|---|
| El plan vence y no ha entrado el cobro | 5 días de gracia con el plan funcionando y un aviso. Pagar en esos días no regala tiempo: el mes cuenta desde el vencimiento. |
| Cobro automático rechazado | Aviso en la app y botón **Cambiar tarjeta**, sin cancelar la suscripción. |
| **Cancelar renovación** | Se cancela en Mercado Pago y conserva el plan (o la prueba) hasta la fecha pagada, sin días de gracia. Si Mercado Pago no responde, la app lo dice y reintenta cada 15 minutos. |
| **Activar renovación automática** con un mes ya pagado | No se cobra hoy: el primer cobro es al terminar lo pagado. |
| Pago sin terminar | **Terminar pago**, **Anular** o **Descartar solicitud**. Mientras se confirma un cobro no se puede abrir otro. |
| Cambio de plan | El plan nuevo rige al aprobarse el pago y los días ya pagados del anterior se suman: 15 días que quedaban + el mes nuevo. Hasta 31 días pasan uno a uno; los meses adelantados que excedan pasan según su valor. El mes gratis no se suma. Con tarjeta, el cobro sigue cada mes en la fecha del cambio y los días de más quedan al final. |
| **Pedir reembolso** | Lo pide el propietario y lo aprueba o rechaza SUPERADMIN en `/platform` → Suscripciones. Es por el valor total. |
| Reembolso o contracargo confirmado | Si ese mes está vigente se quita, y se detienen los cobros automáticos. Un mes ya usado no quita tiempo. Un reembolso parcial hecho en el panel de Mercado Pago solo se registra. |
| Cobro de una suscripción ya cancelada | No cambia el plan y aparece en **Pagos por revisar** para reembolsarlo. |
| Cambio de precio de un plan | Quien ya estaba suscrito conserva su precio. |

Cada 15 minutos la API concilia con Mercado Pago por si se perdió un aviso.

**Webhooks:** además de los eventos de la sección 3, marca **Pagos**,
**Order (Mercado Pago)** y **Contracargos** (`topic_chargebacks_wh`). Los pagos de un mes usan la API de
Orders; los cobros de suscripciones siguen llegando como pagos.

**Correos (opcional):** con `MANAGER_STOCK_SMTP_HOST`, `_PORT`, `_USER`,
`_PASSWORD` y `_FROM` se avisa por correo del pago aprobado o rechazado, inicio y
fin de la prueba, vencimiento, cancelación, reembolso y contracargo. Sin esas
variables los avisos salen solo en la app.

## 5. Controles de seguridad

| Riesgo | Control |
|---|---|
| Webhook falso | Firma HMAC-SHA256 de `x-signature` (`id;request-id;ts`) con comparación en tiempo constante; sin secreto configurado responde 503. |
| Datos manipulados en el webhook o en la URL de retorno | Nunca se usan: cada suscripción/cobro se vuelve a consultar en la API con el access token. |
| Pagar menos o en otra moneda | Se exige `COP` y monto igual al precio del plan (suscripción) y no menor (cobro). |
| Plan ajeno o link manipulado | Solo se aceptan links `https` de dominios de Mercado Pago con `preapproval_plan_id` válido; el plan se identifica por ese id. |
| Reclamar la suscripción de otro | Cada suscripción pertenece a un solo negocio; confirmar exige sesión del propietario, intento de pago vigente del mismo plan y fecha posterior al intento. |
| Cobro duplicado / reintentos | Referencia única por cobro; procesamiento idempotente y transaccional (`BEGIN IMMEDIATE`). |
| Abusar de la prueba gratis | Una prueba por negocio y por pagador de Mercado Pago (se guarda solo un hash del pagador). |
| Doble suscripción | No se puede abrir otra del mismo plan si ya hay una vinculada; al cambiar de plan se cancela la anterior. |
| Inyección de rutas / SSRF | Ids validados con lista blanca `[A-Za-z0-9_-]{1,64}`; host de la API fijo; sin seguir redirecciones; timeout de 10 s. |
| Abuso por volumen | Límite de 120 webhooks/min por IP, 10 confirmaciones/h por negocio y cuerpo máximo de 16 KB. |
| Monto manipulado en la pasarela propia | El backend fija `transaction_amount` con el precio del plan; el formulario solo aporta token, medio de pago y datos del pagador (lista blanca de campos). |
| Pago doble por reintento | `X-Idempotency-Key` = id del intento de pago en cada `POST /v1/orders`. |
| Robo de datos de tarjeta | La tarjeta se escribe en marcos de Mercado Pago (SDK cargado desde `sdk.mercadopago.com`); Manager Stock nunca la recibe. |
| Fuga de secretos | Token y secreto solo en variables de entorno del backend; nunca en respuestas, logs ni frontend. |
| Saltarse el plan desde el navegador | El middleware valida plan y funciones en cada petición (`402`); ocultar botones es solo presentación. |

Requisito de despliegue: el backend debe estar publicado en **HTTPS** con un
dominio propio para que Mercado Pago pueda enviar los webhooks y redirigir al
cliente. En la instalación local/escritorio no hay pasarela: la activación es
manual por SUPERADMIN.

## 6. Pruebas

- `backend/tests/test_mercadopago.py`: firma, verificación en la API (simulada
  con `httpx.MockTransport`), prueba única por negocio y pagador, montos,
  confirmación del propietario, cambio de plan con cancelación, funciones por
  plan y vinculación manual.
- `backend/tests/test_subscriptions.py`: sin plan gratis, links seguros,
  renovaciones y vencimientos.
- `backend/tests/test_mercadopago_checkout.py`: pasarela propia (tarjeta con prueba, prueba única por pagador, tarjeta rechazada, PSE pendiente → webhook, Efecty, montos manipulados, cambio de plan).
- `backend/tests/test_subscription_billing.py`: avisos en cualquier orden, clics simultáneos, respuestas perdidas, gracia, cancelación, reembolsos, contracargos, comprobantes, cambio de precio, conciliación y correos.
- `src/app/components/SubscriptionManager.test.tsx`: cancelar, reactivar, pedir reembolso y anular.
- `src/app/utils/checkout.test.ts`: el formulario nunca envía el monto.
- `src/app/pages/Subscription.test.ts`: validación de links y planes en el frontend.

Antes de salir a producción, haz una compra real de prueba con un usuario de
prueba de Mercado Pago (Tus integraciones → Cuentas de prueba) para confirmar
que tu cuenta envía `external_reference` y los eventos configurados.
