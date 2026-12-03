# ADR-005: Web como producto principal, Android como la misma web y PostgreSQL en la nube

| Campo | Contenido |
|---|---|
| Estado | Aceptado. Reemplaza en parte a [ADR-001](ADR-001-stack.md) (base de datos de producción) |
| Fecha | 2026-12-03 |
| Responsable | Frank Junior Benítez Mosquera |
| Participantes | Frank, Fabián y Miguel (decisión del equipo) |

## Contexto

El código de Manager Stock ya es web (React + FastAPI). La app Android
(Capacitor) y la de Windows (Electron) son esa misma web dentro de un
envoltorio. Había que decidir cuál es el producto principal y qué base de
datos usa en producción.

Lo que pesaba en la decisión:

- El modelo es un SaaS con planes mensuales para muchos negocios pequeños:
  importa que el cliente pruebe rápido (un enlace) y que cada arreglo llegue a
  todos a la vez.
- El instalador de Windows pesa unos 116 MB y SmartScreen lo marca como
  peligroso hasta firmarlo con un certificado pago que se renueva cada año.
- El «modo escritorio sin conexión» del prototipo duplicaba unas 2.800 líneas
  de la lógica del servidor en el cliente: cada función nueva se hacía dos veces.
- SQLite solo deja escribir a una conexión a la vez (ADR-001 ya lo anotaba como
  riesgo), y en el hosting gratuito de prueba los datos se pierden en cada
  despliegue o reinicio.
- El mesero y el escáner necesitan celular; el dueño quiere ver sus ventas
  desde cualquier parte.

## Opciones consideradas

| Opción | Qué es | Base de datos | A favor | En contra |
|---|---|---|---|---|
| **A. Web + Android** | Web como producto principal; la app Android es la misma web (mesero, escáner) | PostgreSQL en la nube | Se prueba con un enlace; actualizaciones al instante; un solo código y una sola base | Necesita internet (se mitiga con la cola de ventas sin conexión del POS) |
| B. Escritorio conectado | El `.exe` como producto principal, conectado a la nube | PostgreSQL en la nube + SQLite local | Se siente como programa instalado; acceso directo a impresora y cajón | Certificado anual, instalador de 116 MB, cada cliente debe actualizar |
| C. Escritorio independiente | Programa en el PC del negocio, sin servidor central | SQLite en el PC | Funciona sin internet | Deja de ser SaaS; sin acceso desde el celular; riesgo de perder datos; difícil cobrar suscripción |

## Decisión

Opción A, elegida por el equipo el 2026-12-03:

- **Producto principal:** la aplicación web, instalable desde Chrome o Edge.
- **Android:** la misma web empaquetada con Capacitor, para el mesero y el
  escáner con la cámara.
- **Escritorio (Electron):** solo como cliente conectado y solo cuando un
  cliente necesite hardware que el navegador no maneja (impresora térmica
  directa, cajón de dinero o báscula). Se elimina el modo sin conexión que
  duplicaba la lógica del servidor.
- **Base de datos de producción:** PostgreSQL administrado en la nube. SQLite
  se queda para desarrollo local y pruebas automáticas; la CI prueba ambas.
- **Respaldos:** con PostgreSQL los hace el proveedor; los respaldos de la app
  siguen siendo solo para SQLite.
- **Sin conexión:** el punto de venta guarda en el equipo las ventas en
  efectivo y con pago digital (Nequi, Daviplata, Bre-B con referencia) hechas
  con la caja ya abierta, y las envía al volver internet con su clave de
  idempotencia, sin duplicarlas. El stock que quede negativo se marca para
  revisión. Fiado y tarjeta esperan a tener internet.
- **Escáner:** la librería de lectura se incluye dentro de la app en lugar de
  descargarla de un CDN (cierra PEN-22).

## Consecuencias

**Beneficios**
- Un solo código, un solo servidor y una sola base; los arreglos llegan a
  todos los clientes al instante.
- Varios negocios pueden escribir a la vez; los datos sobreviven a despliegues
  y reinicios.
- Desaparecen el certificado de firma y el instalador como requisito para
  vender.

**Costos y riesgos**
- Hay que pagar hosting y un dominio propio con `https` (lo exige la cámara
  del escáner en el navegador). Queda pendiente escoger proveedor.
- Las consultas están escritas con la sintaxis de SQLite: el backend las
  traduce para PostgreSQL y las migraciones nuevas deben escribirse para que
  funcionen en las dos bases.
- Sin internet solo funciona la cola del punto de venta; el resto de la app
  necesita conexión.
- Revisar el documento de formulación del proyecto: si pide «aplicación de
  escritorio» o «aplicación móvil», dejar escrito que una web instalable con
  versión Android lo cumple.

## Trazabilidad

- Documento de la decisión del equipo (comparación de opciones y votos),
  2026-12-02 / 2026-12-03.
- Prototipo: ramas `feat/postgresql` (PostgreSQL), `chore/quitar-modo-local`
  (sin modo local ni datos de demostración en los instaladores),
  `fix/escaner-sin-cdn` (PEN-22) y `feat/pos-sin-conexion` (cola del POS sin
  conexión). Se portan al oficial en etapas posteriores.
- Pendientes relacionados: PEN-22 (librería del escáner desde CDN).
