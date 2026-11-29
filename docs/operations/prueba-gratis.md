# Probar Manager Stock en internet gratis (con pagos de prueba)

Objetivo: tener la app en una dirección pública con HTTPS, gratis, y comprar un
plan como lo haría un cliente, usando el **modo de prueba de Mercado Pago**
(nadie paga dinero real).

## Opción A — Render gratis (recomendada para probar)

Te da una dirección gratis como `https://manager-stock.onrender.com`, con HTTPS
incluido. No necesitas comprar dominio.

Limitaciones del plan gratis:

- Se **duerme tras 15 minutos sin visitas**. La primera visita después tarda
  hasta 1 minuto en despertar.
- **La base de datos se borra** cuando se duerme, se reinicia o se vuelve a
  desplegar. Cada sesión de prueba empieza desde cero: el SUPERADMIN se vuelve
  a crear solo; las cuentas de negocio hay que registrarlas de nuevo.

Sirve para probar. Para clientes reales usa Railway (ver `despliegue.md`).

### 1. Credenciales de prueba de Mercado Pago

1. Entra a https://www.mercadopago.com.co/developers/panel/app y crea una
   aplicación. Tipo de pago: **Pagos online**; producto: **Checkout Bricks /
   Checkout API** y **Suscripciones**.
2. En **Cuentas de prueba** crea dos usuarios de prueba de Colombia:
   - **Vendedor**: recibe el dinero.
   - **Comprador**: el que paga.

   Guarda el correo y la contraseña de cada uno.
3. En **Credenciales de prueba** copia la **Public Key** (`TEST-...`) y el
   **Access Token** (`TEST-...`).

   Si al probar la suscripción con tarjeta Mercado Pago la rechaza por las
   credenciales, inicia sesión con el **usuario vendedor de prueba**, crea ahí
   la aplicación y usa sus credenciales. Mercado Pago pide esto para algunas
   pruebas de suscripciones.

### 2. Publicar en Render

1. Crea una cuenta en https://render.com con tu GitHub.
2. Pulsa **New → Blueprint** y elige el repositorio `JUNI00R89/Manager_Stock-`.
   - Rama: `feat/suscripciones-mercadopago`. Cuando se fusione el PR, usa `main`.
   - Render lee el archivo `render.yaml`.
3. Render te pedirá estas variables:

   | Variable | Qué poner |
   |---|---|
   | `MANAGER_STOCK_SUPERADMIN_EMAIL` | Tu correo de administrador de la plataforma |
   | `MANAGER_STOCK_SUPERADMIN_PASSWORD` | Una contraseña de **12+ caracteres** |
   | `MERCADOPAGO_PUBLIC_KEY` | `TEST-...` |
   | `MERCADOPAGO_ACCESS_TOKEN` | `TEST-...` |
   | `MERCADOPAGO_WEBHOOK_SECRET` | Déjala vacía por ahora (paso 3) |

   La dirección pública (`MANAGER_STOCK_PUBLIC_URL`) se toma sola de Render.
4. Pulsa **Apply**. El primer despliegue tarda unos minutos. Si falla al compilar por falta de memoria, agrega en Render la variable de compilación `NODE_OPTIONS=--max-old-space-size=384` y vuelve a desplegar. Al terminar, abre
   `https://<tu-servicio>.onrender.com/api/health`: debe responder
   `{"status":"ok",...}`.

### 3. Conectar el webhook (para que los pagos activen el plan)

1. En tu aplicación de Mercado Pago, en **Webhooks**, ve a **Modo de prueba**:
   - URL: `https://<tu-servicio>.onrender.com/api/webhooks/mercadopago`
   - Eventos: **Pagos**, **Planes y suscripciones** y **Pagos recurrentes**
     (o «Suscripciones»).
2. Copia la **clave secreta** que muestra Mercado Pago.
3. En Render: **Environment → MERCADOPAGO_WEBHOOK_SECRET** → pégala y guarda.
   El servicio se reinicia (y la base vuelve a empezar de cero).

### 4. Probar como un cliente normal

Abre la app en una **ventana de incógnito** y sigue el recorrido:

1. **Registrarse**: crea una cuenta y configura el negocio.
   - Arriba verás «Tu negocio no tiene un plan activo» (modo solo lectura).
   - Intenta crear un producto: la app no lo permite.
2. **Planes** → **Empezar mes gratis** en Emprendedor. Te lleva a la página de
   pago propia (`/subscription/checkout`).
3. **Tarjeta (suscripción con mes gratis)**: usa una tarjeta de prueba de
   Colombia de la tabla de Mercado Pago (Tus integraciones → Tarjetas de prueba):
   - Nombre del titular: **APRO** (pago aprobado), **OTHE** (rechazado) o
     **CONT** (pendiente).
   - Vencimiento: `11/30`. CVV: `123`.
   - Documento: el de prueba que indique la tabla (p. ej. `123456789`).
   - Correo: el del **usuario comprador de prueba**.

   Resultado esperado con APRO: mensaje «Empezó tu mes gratis». Desaparece el
   aviso de solo lectura y ya puedes crear productos y vender.
4. **Funciones por plan**: con Emprendedor, Compras, Conteos y Traslados salen
   con candado. Desde Planes, cambia a **Negocio** pagando con la opción
   **PSE, Efecty y más**:
   - **PSE**: elige el banco de prueba que ofrece el formulario. Te redirige al
     simulador del banco y vuelve a la app con «Estamos confirmando tu pago».
   - **Efecty**: genera un comprobante de prueba. Queda pendiente hasta que
     Mercado Pago lo marca como pagado.
   - **Tarjeta APRO** en esta opción: se aprueba al instante.

   Al aprobarse, el plan pasa a Negocio y se abren Compras y Roles personalizados.
5. **Tarjeta rechazada**: repite con el titular **OTHE**. Debes ver un mensaje
   de rechazo, y el plan no cambia.
6. **SUPERADMIN**: inicia sesión con el correo del paso 2 para ver los negocios
   y sus suscripciones.

Si el plan no se activa tras pagar, revisa en Mercado Pago → **Webhooks → Ver
notificaciones** que el envío respondió `200`. En Render, revisa los **Logs**.

## Opción B — Desde tu computador con un túnel gratis

Sirve si quieres que los datos **no se borren**. La app corre en tu PC y
Cloudflare te da una dirección HTTPS gratis mientras el PC esté encendido.

```bash
docker build -t manager-stock .
docker run -p 8000:8000 -v manager-stock-data:/data \
  -e MANAGER_STOCK_PUBLIC_URL=https://<la-url-del-tunel> \
  -e MERCADOPAGO_PUBLIC_KEY=TEST-... -e MERCADOPAGO_ACCESS_TOKEN=TEST-... \
  -e MERCADOPAGO_WEBHOOK_SECRET=... \
  -e MANAGER_STOCK_SUPERADMIN_EMAIL=... -e MANAGER_STOCK_SUPERADMIN_PASSWORD=... \
  manager-stock
```

En otra terminal (instala `cloudflared` desde la página de Cloudflare):

```bash
cloudflared tunnel --url http://localhost:8000
```

Te muestra una URL `https://xxxx.trycloudflare.com`. Úsala en
`MANAGER_STOCK_PUBLIC_URL` y en el webhook de Mercado Pago. Cambia cada vez
que reinicias el túnel.

## Antes de cobrar de verdad

1. Cambia a las **credenciales de producción** (`APP_USR-...`) y configura el
   webhook en **modo producción**.
2. Publica en un plan con disco persistente (Railway, ver `despliegue.md`) y,
   si quieres, con dominio propio.
3. Haz una compra real pequeña y cancélala desde Mercado Pago para confirmar
   todo el ciclo.
