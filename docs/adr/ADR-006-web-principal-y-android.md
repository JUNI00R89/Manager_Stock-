# ADR-006: La web como producto principal y Android como la misma web

| Campo | Contenido |
|---|---|
| Estado | Aceptado. La base de datos de producción la define [ADR-005](ADR-005-postgresql-en-produccion.md) |
| Fecha | 2026-12-03 |
| Responsable | Frank Junior Benítez Mosquera |
| Participantes | Frank, Fabián y Miguel (decisión del equipo) |

## Contexto

El código de Manager Stock ya es web (React + FastAPI). En el prototipo, la app
Android (Capacitor) y la de Windows (Electron) eran esa misma web dentro de un
envoltorio. Había que decidir cuál es el producto principal, en qué plataformas
se entrega y cómo se despliega.

Lo que pesaba en la decisión:

- El modelo es un SaaS con planes mensuales para muchos negocios pequeños:
  importa que el cliente pruebe rápido (un enlace) y que cada arreglo llegue a
  todos a la vez.
- El instalador de Windows pesaba unos 116 MB y SmartScreen lo marcaba como
  peligroso hasta firmarlo con un certificado pago que se renueva cada año.
- El «modo escritorio sin conexión» duplicaba unas 2.800 líneas de la lógica
  del servidor en el cliente: cada función nueva se hacía dos veces.
- El mesero y el escáner necesitan celular; el dueño quiere ver sus ventas
  desde cualquier parte.

## Opciones consideradas

| Opción | Qué es | A favor | En contra |
|---|---|---|---|
| **A. Web + Android** | La web es el producto principal; Android es la misma web (mesero, escáner) | Se prueba con un enlace; actualizaciones al instante; un solo código | Necesita internet (se mitiga con la cola sin conexión) |
| B. Escritorio conectado | El `.exe` como producto principal, conectado a la nube | Se siente como programa instalado; acceso directo a impresora y cajón | Certificado anual, instalador pesado, cada cliente debe actualizar |
| C. Escritorio independiente | Programa en el PC del negocio, sin servidor central | Funciona sin internet | Deja de ser SaaS; sin acceso desde el celular; riesgo de perder datos; difícil cobrar suscripción |

## Decisión

Opción A, elegida por el equipo el 2026-12-03:

- **Producto principal:** la aplicación web, instalable desde el navegador
  (Chrome, Edge o Android) y capaz de abrir sin internet con los últimos datos
  guardados (Sincronización 4).
- **Android:** la misma web empaquetada con Capacitor, para el mesero y el
  escáner con la cámara.
- **Escritorio (Electron):** solo como cliente conectado y solo si un cliente
  necesita hardware que el navegador no maneja (impresora térmica directa,
  cajón de dinero o báscula). El modo escritorio sin conexión se retiró en la
  Sincronización 3 (PEN-16).
- **Sin conexión:** la web guarda en el equipo las operaciones de cada negocio y
  las envía al volver internet con su `Idempotency-Key`; el servidor las aplica
  una sola vez (migración 017). Lo que el servidor rechace queda marcado para
  revisión (PEN-37).
- **Despliegue:** el oficial mantiene su propio despliegue (`Dockerfile`,
  `render.yaml` y las guías de `docs/operations/`). Los archivos de despliegue
  del prototipo (`.env.nube`, `.env.android` y su `render.yaml`) no se portan.

## Consecuencias

**Beneficios**
- Un solo código y un solo servidor; los arreglos llegan a todos los clientes
  al instante.
- Desaparecen el certificado de firma y el instalador de Windows como requisito
  para vender.

**Costos y riesgos**
- Hay que pagar hosting y un dominio propio con `https` (lo exige la cámara del
  escáner en el navegador). Falta escoger el proveedor de PostgreSQL (PEN-39).
- La app Android con Capacitor (`android/`, `capacitor.config.ts`) y el lector
  de códigos por Bluetooth del prototipo (`lector-bluetooth/`) todavía no están
  en el oficial (PEN-29). Publicar sus APK exige un lugar de descarga propio del
  oficial y una firma de publicación, no la de depuración del prototipo.
- Revisar el documento de formulación del proyecto: si pide «aplicación de
  escritorio» o «aplicación móvil», dejar escrito que una web instalable con
  versión Android lo cumple.

## Trazabilidad

- Decisión del equipo (comparación de opciones), 2026-12-02 / 2026-12-03.
  Quedó escrita en la rama `docs/adr-005-web-android-postgres`, que no se
  mezcló; la parte de PostgreSQL pasó a ADR-005.
- Sincronizaciones 3 y 4 (`docs/plan-etapas.md`): retiro del modo escritorio,
  POS y operaciones sin conexión, web instalable.
- Pendientes relacionados: PEN-16 (cerrado), PEN-29, PEN-37, PEN-39.
