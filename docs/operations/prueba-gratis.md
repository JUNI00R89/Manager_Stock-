# Probar los pagos sin plata real

La app corre en tu computador y un túnel gratis de Cloudflare le da una dirección
HTTPS mientras el equipo esté encendido. Nadie paga dinero real.

## 1. Llaves de prueba

En https://www.mercadopago.com.co/developers/panel/app, abre la aplicación y copia
**Pruebas → Credenciales de prueba**. Pueden empezar por `APP_USR-`: confirma que el
**User ID** sea el de la cuenta vendedora de prueba.

Esas llaves sirven para suscripciones, pago de un mes, PSE, Efecty y el reembolso de esos
pagos. Solo el reembolso de un cobro automático pide credenciales de producción (PEN-44).

## 2. Arrancar

```bash
cloudflared tunnel --url http://localhost:8000   # muestra https://xxxx.trycloudflare.com

docker build -t manager-stock .
docker run -p 8000:8000 -v manager-stock-data:/data \
  -e MANAGER_STOCK_PUBLIC_URL=https://xxxx.trycloudflare.com \
  -e MERCADOPAGO_PUBLIC_KEY=... -e MERCADOPAGO_ACCESS_TOKEN=... \
  -e MERCADOPAGO_WEBHOOK_SECRET=... \
  -e MANAGER_STOCK_SUPERADMIN_EMAIL=... -e MANAGER_STOCK_SUPERADMIN_PASSWORD=... \
  manager-stock
```

La dirección cambia cada vez que reinicias el túnel. En **Webhooks → Modo de prueba**
pon `https://xxxx.trycloudflare.com/api/webhooks/mercadopago` con los eventos de
`despliegue.md`, y copia la clave secreta en `MERCADOPAGO_WEBHOOK_SECRET`.

## 3. Comprar como cliente

1. Regístrate con el **correo del comprador de prueba** (`test_user_...@testuser.com`).
2. En **Planes**, elige uno y paga con una tarjeta de prueba: Mastercard
   `5254 1336 7440 3564`, vencimiento `11/30`, CVV `123`, documento `123456789`.
3. El nombre del titular decide el resultado: `APRO` aprobada, `OTHE` rechazada,
   `FUND` sin cupo.
4. Prueba también cambiar de plan, cambiar la tarjeta y cancelar.

## Antes de cobrar de verdad

1. Cambia a las credenciales de producción y configura el webhook en modo producción.
2. Publica con disco persistente o PostgreSQL (ver `despliegue.md`).
3. Haz una compra real pequeña, reembólsala y cancélala.
