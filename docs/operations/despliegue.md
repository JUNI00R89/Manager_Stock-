# Despliegue en producción

Manager Stock se publica como **un solo servicio**: la imagen Docker compila la
web (Vite) y la sirve desde la API (FastAPI) en el mismo dominio HTTPS. Los
datos (base SQLite, fotos de productos y copias de seguridad) viven en `/data`,
que debe ser un **volumen persistente**.

## Dónde publicarlo

| Opción | Costo aprox. | Por qué |
|---|---|---|
| **Railway** (recomendado para empezar) | Plan Hobby USD 5/mes (incluye USD 5 de consumo) + volumen USD 0,15/GB/mes | Despliega directo desde GitHub con el `Dockerfile`, HTTPS automático, volumen persistente y dominio propio en minutos. |
| Render | Servicio web pago + disco persistente | Similar a Railway. El plan gratis no sirve: no tiene disco persistente y se apaga. |
| VPS (DigitalOcean, Hetzner, Vultr) | Desde ~USD 5–6/mes | Máximo control y menor costo a escala, pero tú administras el servidor, las actualizaciones y el HTTPS. |

No sirven Vercel, Netlify ni GitHub Pages: solo publican la web. Tampoco una
plataforma "serverless": la API necesita disco persistente para SQLite y un
proceso que siga corriendo para las tareas de mantenimiento.

Dominio: compra uno (por ejemplo `managerstock.co` o `.com.co`) y apúntalo al
servicio. Mercado Pago exige HTTPS para la pasarela y para los webhooks.

## Railway paso a paso

1. En railway.com crea un proyecto con **Deploy from GitHub repo** y elige
   `JUNI00R89/Manager_Stock-` en la rama `main`. Railway detecta el `Dockerfile`.
2. En el servicio, **Settings → Volumes → Add volume** y móntalo en `/data`.
3. En **Variables** agrega:

   | Variable | Valor |
   |---|---|
   | `MANAGER_STOCK_PUBLIC_URL` | `https://tu-dominio` (sin `/` al final) |
   | `MERCADOPAGO_PUBLIC_KEY` | Public Key de Mercado Pago (`TEST-...` para pruebas, `APP_USR-...` en producción) |
   | `MERCADOPAGO_ACCESS_TOKEN` | Access Token de Mercado Pago (**secreto**) |
   | `MERCADOPAGO_WEBHOOK_SECRET` | Clave secreta de Webhooks de Mercado Pago (**secreto**) |

   `PORT` lo pone Railway. No hace falta `MANAGER_STOCK_CORS_ORIGINS`: la web y
   la API comparten dominio.
4. **Settings → Networking → Custom domain**: agrega tu dominio y crea en tu
   proveedor de dominio el registro DNS que te indique Railway.
5. Crea el SUPERADMIN, una sola vez, desde la consola del servicio
   (`railway ssh`, o **…→ Shell** en el panel):
   ```bash
   python scripts/create_superadmin.py
   ```
6. Verifica `https://tu-dominio/api/health`: debe responder `{"status": "ok", ...}`.

Cada push a `main` vuelve a desplegar. La base no se pierde: está en el volumen.
Las migraciones se aplican solas al arrancar, y antes se hace una copia en
`/data/backups`.

## Configurar Mercado Pago

En **Tus integraciones → (tu aplicación)**:

1. **Credenciales**: copia la Public Key y el Access Token. Empieza con las de
   **prueba**; cuando todo funcione, cámbialas por las de producción.
2. **Webhooks**:
   - URL: `https://tu-dominio/api/webhooks/mercadopago`.
   - Eventos: **Pagos**, **Planes y suscripciones**, **Pagos recurrentes**
     (`subscription_authorized_payment`), **Order (Mercado Pago)** y **Contracargos**.
   - Copia la **clave secreta** en `MERCADOPAGO_WEBHOOK_SECRET`.
3. Para probar, usa las **cuentas de prueba** y las tarjetas de prueba de
   Mercado Pago. PSE y Efecty también tienen modo de prueba.

La guía de pagos completa está en `suscripciones-mercadopago.md`.

## Seguridad del despliegue

- El contenedor corre **sin root** (usuario `app`). Solo el arranque ajusta los
  permisos de `/data`.
- Cabeceras de seguridad en todas las respuestas: `nosniff`, `DENY` para
  iframes, `Referrer-Policy`, HSTS bajo HTTPS y `no-store` en la API.
- Nunca se sirve un archivo fuera de la carpeta compilada (protección contra `../`).
- Los secretos solo van en las variables del servicio, nunca en el repositorio
  ni con prefijo `VITE_`.
- `--proxy-headers`: los límites de intentos usan la IP real del cliente que
  reporta la plataforma.

## Probar la imagen localmente

```bash
docker build -t manager-stock .
docker run -p 8000:8000 -v manager-stock-data:/data manager-stock
```

Abre `http://localhost:8000`.

## PostgreSQL (ADR-005)

La API también funciona con PostgreSQL: define `MANAGER_STOCK_DATABASE_URL`
con la cadena de conexión del proveedor (por ejemplo, la base PostgreSQL de
Railway). La base debe existir y estar vacía la primera vez: la API crea el
esquema (`database/postgres/schema.sql`) y aplica las migraciones al arrancar.
Con PostgreSQL las copias de seguridad las hace el proveedor; el volumen `/data`
sigue guardando las fotos de los productos. Esta guía y el `Dockerfile` siguen
usando SQLite por defecto hasta elegir el proveedor (PEN-39).
