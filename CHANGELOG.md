# Changelog

Todos los cambios relevantes del proyecto se registran en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa [Versionado Semántico](https://semver.org/lang/es/).
Categorías: Added, Changed, Deprecated, Removed, Fixed, Security.

## [Unreleased]

### Added
- App de Android (`android/`, Capacitor 8.6.0): la misma web empaquetada y
  conectada al servidor publicado (`.env.android`). Se arma con
  `npm run android:apk`; cierra PEN-29.
- QR del afiche con destino editable: el afiche impreso lleva siempre a
  `/qr/afiche` y el SUPERADMIN elige desde Plataforma a dónde manda, sin volver
  a imprimir (migración 019).
- Pantalla de mesero para celular en negocios de comidas: cada empleado puede
  ver la app completa, la pantalla de mesero o la pantalla compartida con PIN;
  rol Mesero que trae el sistema (migración 020).
- El personal del restaurante con PIN y los ajustes del restaurante y del menú
  se guardan en el servidor, no solo en el navegador; el PIN va cifrado (#43).

### Changed
- README con capturas de cada tipo de negocio, un GIF de una venta completa,
  enlaces a la app publicada y a la descarga de Android, e índice
  (`docs/img/readme/`).
- Descargas: la app de Android y el lector de códigos aparecen disponibles y se
  descargan de la versión v1.1.0 publicada en el repositorio; Windows y Linux
  quedan como «Próximamente» y iPhone remite a la app web.

### Fixed
- Crear o listar traslados entre ubicaciones ya no da error 500.
- El nombre de la ubicación se ve en las listas de bodega, traslados y entradas.
- El selector de rol de cada usuario tiene nombre para el lector de pantalla (#42).
- Gestionar pedidos incluye ver el menú, y los pedidos muestran el nombre de la
  mesa con que se tomaron (#43).
- Con el stock negativo apagado nadie deja existencias bajo cero, tampoco el
  dueño ni el administrador; el permiso `inventory.negative` solo deja cambiar
  esa opción (#36).
- En el celular las pantallas se acomodan en una columna.
- La agenda de servicios pasa de semana o de día (Anterior, Hoy, Siguiente) y
  las citas se abren con el teclado.
- Los campos de bodega tienen nombre para el lector de pantalla; en el POS del
  celular una barra «Ver carrito» lleva al carrito y «Cobrar» avisa que falta
  el método de pago.
- En el hotel, «Salida vencida» en las habitaciones ocupadas que ya debían
  salir y «Abonos menos devoluciones» en lugar de «Cobrado neto»; el botón de
  cerrar los diálogos se llama «Cerrar».

## [1.0.0] - 2026-12-08

Primera versión del repositorio oficial: el prototipo portado por etapas (0 a
12) con sus pruebas y evidencias. Lo que no se portó queda en
`docs/pendientes.md` (Firebase, PEN-32; Android con Capacitor, PEN-29).

### Added
- App Android del lector Bluetooth (`lector-bluetooth/`): convierte el
  teléfono en un lector que escribe el código y pulsa Enter en el computador,
  sin internet; reconoce el código en el teléfono con ZXing core 3.5.3.
- Mediciones de los requisitos no funcionales de la 1.0.0
  (`docs/testing/mediciones-rnf-1.0.0.md`): tiempos de las vistas, lector,
  anchos de 320 px a 4K, Edge y accesibilidad básica.
- Sincronización 5 con el prototipo: lector de códigos en toda la app (caja,
  restaurante, bodega, hotel, servicios, nueva venta, devoluciones y
  productos); cada lectura dice si se añadió, no existe o falta stock; tolera
  el retraso de los lectores Bluetooth y acepta el EAN-13 leído como UPC-A;
  impresión de etiquetas con el código guardado de cada producto (EAN-13 o
  Code 128).
- Cierre (etapa 12, parte 1): lanzadores de Windows (`INICIAR_MANAGER_STOCK`,
  `INICIAR_MANAGER_STOCK_LAN`, `PREPARAR_BACKEND`, `CREAR_SUPERADMIN`,
  `CREAR_DATOS_DE_PRUEBA`) y sus versiones `.sh` para Linux y macOS; contrato
  `docs/api/openapi.json` generado desde el código con
  `scripts/export_openapi.py`, comprobado en la CI; README completo; ADR-006
  (web principal y Android) y ADR-007 (sin plan gratis, con un mes de prueba).
- Sincronización 4 con el prototipo: la app web abre y muestra los últimos
  datos guardados aunque no haya internet; las operaciones de cada negocio
  (entradas, salidas, ajustes, compras, pedidos, citas, hotel, etc.) quedan en
  una cola y se envían al volver la conexión, y el servidor las aplica una sola
  vez (migración 017); la app web se puede instalar; elegir un plan en la
  página de inicio lleva hasta el pago; los empleados se asignan por negocio;
  prueba de aislamiento entre negocios sobre todas las rutas de la API.
- Pasarela completa (migración 018): cancelar y reactivar la renovación, cambiar
  la tarjeta, historial de pagos, reembolsos con aprobación del SUPERADMIN,
  contracargos, 5 días de gracia, correos opcionales y conciliación con Mercado
  Pago cada 15 minutos. Cada pago suma un mes calendario (antes 30 días). Corrige
  cobros dobles por avisos en desorden, clics repetidos o respuestas perdidas.
  Se retira el despliegue de prueba en Render.
- Sincronización 3 con el prototipo: contraseñas seguras, sesión que se
  renueva con el uso, «mantener sesión iniciada» (30 días), aceptación de los
  Términos y la Política de datos (páginas `/terminos` y `/privacidad`,
  migración 016); PostgreSQL en producción con SQLite para desarrollo y
  pruebas (ADR-005); ventas del POS sin conexión que se envían al volver
  internet; tutorial de bienvenida; punto de conexión verde/rojo; escáner con
  ZXing incluido en la app; «Suscripción» en el menú del propietario.
- Plataforma (etapa 11, parte 2): prueba de integración completa, prueba de
  edición de catálogos, prueba de navegador del comercio y scripts de datos de
  demostración por tipo de negocio.
- Plataforma (etapa 11, parte 1): API y pantalla de administración global
  para el SUPERADMIN en `/platform` (resumen, negocios, suscripciones,
  usuarios, soporte y auditoría con exportación a CSV); pruebas de permisos
  y de métricas de ventas en la CI.
- Hotel (etapa 9): pantalla «Hoy» con llegadas y salidas, calendario de
  disponibilidad para mover reservas, habitaciones, cuenta del huésped con
  consumos que descuentan inventario, abonos en caja, devoluciones, recibo
  imprimible, tablero de limpieza e informe de ingresos.
- Servicios y citas (etapa 10): catálogo de servicios, profesionales con
  horario semanal, agenda de citas que se pueden mover con mouse, dedo o
  teclado, y cobro de la cita atendida como venta con varios medios de pago
  y devoluciones parciales.
- Suscripciones con Mercado Pago: link por plan ligado a un intento de pago,
  webhook con firma HMAC, verificación de cada suscripción y cobro en la API de
  Mercado Pago, confirmación al volver del pago, cancelación de la suscripción
  anterior al cambiar de plan y vinculación manual por SUPERADMIN
  (`docs/operations/suscripciones-mercadopago.md`).
- Funciones por plan validadas en la API (402): roles personalizados,
  importación Excel y compras desde Negocio; traslados, conteos y auditoría en
  Empresarial. La interfaz muestra candados y explica qué plan las incluye.
- Pasarela de pago propia con Checkout Bricks de Mercado Pago: suscripción con
  tarjeta (renovación automática y mes gratis) y pago mensual con PSE (incluye
  Nequi como banco), Efecty o tarjeta, con el diseño y la URL de la app.
- Despliegue en producción: `Dockerfile` (web + API en un servicio, volumen
  `/data`, usuario sin root), cabeceras de seguridad y guía
  `docs/operations/despliegue.md` (Railway recomendado).
- Prueba gratis en Render (`render.yaml`) con guía paso a paso y pagos de prueba
  (`docs/operations/prueba-gratis.md`); SUPERADMIN inicial desde variables de entorno.
- Sincronización 2 con el prototipo: fiado (ventas a crédito por cliente con
  cupo y abonos en caja), adicionales por producto, menú lateral
  personalizable por usuario, página «Mi cuenta» (cambiar contraseña y cerrar
  las demás sesiones), restablecer la contraseña de empleados, ficha rápida
  para crear el producto escaneado, estilo editorial y modo claro renovado,
  copias de seguridad con fotos y restauración ensayada, SUPERADMIN desde
  variables de entorno y migraciones 009 a 012 del prototipo.
- Restaurante (etapa 8): mesas, toma de pedidos del mesero con
  adicionales, tablero de cocina, lista de pedidos con cobro al entregar
  (efectivo, tarjeta, transferencia o pago digital), carta, recetas con
  costeo del plato y ajustes del restaurante. Firebase queda aplazado
  (PEN-32).
- Repositorio oficial con `.gitignore`, README inicial y `.gitattributes`.
- Configuración base: dependencias de npm y Python, `package-lock.json`,
  Vite, TypeScript, PostCSS, Vitest, pytest y `.env.example` comentado.
- Licencia propietaria y atribuciones de terceros.
- Este CHANGELOG.
- Guías de colaboración (`CONTRIBUTING.md`, con equipo y roles) y de
  seguridad (`SECURITY.md`).
- Código de conducta (`CODE_OF_CONDUCT.md`).
- Sección «Autores» en el README.
- `.github/CODEOWNERS`, plantilla de pull request y plantillas de issues
  (historia, defecto y tarea técnica).
- Estructura de `docs/` (adr, architecture, api, data, security, testing,
  operations, evidence), matriz de evidencias y registro de pendientes.
- Plan de etapas (`docs/plan-etapas.md`) y declaración de uso de IA.
- ADR-001 (stack FastAPI + SQLite + React/Vite) y ADR-002 (flujo de ramas).
- Backlog con la trazabilidad de los 20 RF, 12 RNF y 13 épicas
  (`docs/backlog.md`) y sprints R1 a R5 del repositorio oficial (`docs/sprints/`).
- Integración continua con GitHub Actions (`.github/workflows/ci.yml`):
  `npm ci`, Vitest, build de Vite, `pip install`, pytest, `npm audit` y
  `pip-audit` en cada pull request y en cada push a `main`.
- Base de datos SQLite con el esquema completo y migraciones idempotentes al
  arrancar (ADR-003).
- Backend núcleo (FastAPI): registro, inicio y cierre de sesión, salud de la
  API, dashboard, bitácora, configuración del negocio con cambio de tipo
  recuperable por 15 días, empleados, roles personalizados, suspensión y
  soporte del propietario.
- Scripts para crear el SUPERADMIN y hacer copias de seguridad.
- Pruebas de backend: autenticación y seguridad, núcleo del negocio y soporte.
- Frontend base (React + Vite): estilos, componentes de interfaz, contextos de
  sesión, negocio, tema y diseño, permisos por rol y ruta, cliente de la API,
  marco persistente con menú, landing, descargas, login, registro,
  configuración inicial, dashboard con pronóstico de ingresos y riesgo de
  productos, configuración, usuarios y roles, bitácora y pantalla de negocio
  suspendido con soporte.
- Pruebas de frontend (Vitest): 15 archivos.
- Catálogo: productos con categorías por tipo de negocio, fotos, SKU
  automático por categoría cuando viene vacío, archivado e importación de
  productos nuevos desde Excel o CSV con vista previa y plantilla.
- Ventas y caja: turnos con efectivo esperado y diferencia, ventas con
  descuentos, impuesto y pagos mixtos, pagos locales (Nequi, Daviplata, Bre-B)
  con referencia, devoluciones parciales y anulación solo en turnos abiertos.
- Punto de venta con escáner de códigos, carritos guardados, billetes rápidos
  y atajos de teclado; listado, detalle y registro manual de ventas,
  reportes con exportación CSV y centro de alertas.
- Clientes con historial de compras y preparación de facturación electrónica
  (borradores internos; la emisión ante la DIAN queda pendiente de un
  proveedor tecnológico, ver `docs/facturacion-colombia.md`).
- Proveedores con los productos que suministran, y órdenes de compra que al
  recibirse suman existencias y promedian el costo (costo promedio ponderado).
- Bodega: entradas, salidas, mermas con motivo, ajustes, lotes y vencimientos,
  ubicaciones, traslados entre ubicaciones, conteos físicos a ciegas con
  aprobación de un encargado, historial de movimientos, resumen, alertas,
  reportes, sugerencias de reposición y configuración.
- Migraciones SQL numeradas 001 a 008 con control de versión y checksum.
- Copias de seguridad verificadas, automáticas cada día y antes de migrar,
  y script de restauración.
- PWA: manifiesto e ícono para instalar la app web.
- Suscripciones: planes Gratis, Emprendedor, Negocio y Empresarial con límites
  de usuarios y productos, solicitud de plan por el propietario, página de
  suscripción con pago opcional por link de Mercado Pago, y verificación,
  renovación mensual y cancelación por el SUPERADMIN (30 días por cobro y
  referencias de pago únicas).

### Changed
- `commerce`, `returns` y `count_reviews` pasan a `backend/routers/` con
  imports directos (cierra PEN-23 y PEN-24).
- TypeScript estricto (`strict` y `noUnusedLocals`).
- Fabián y Miguel son colaboradores del repositorio: cada PR lo aprueba el
  revisor del plan y la autoría de cada commit refleja quién lo escribió.
- `CODEOWNERS` asigna a Miguel Ángel Castilla Bedoya (`@Macabe-ai`) las
  rutas de frontend base, restaurante, hotel y servicios.
- Sincronización con el prototipo (PR #9 a #16) en lo ya portado: frontend
  base al día (carga diferida de páginas, dashboard con ventas netas de
  devoluciones, usuarios y roles, métricas), formato Prettier en todo el
  frontend y el CI verifica formato y tipos.
- El esquema nuevo se gestiona con migraciones SQL numeradas (ADR-004, que
  reemplaza parcialmente a ADR-003).
- Las copias de seguridad van por defecto a `backups/` junto a la base, con
  manifiesto SHA-256.
- El CI exige que pasen las pruebas de backend y de frontend y que compile el build.

### Fixed
- Los buscadores del POS y de Productos y el nombre libre del cliente tienen
  nombre accesible para lectores de pantalla.
- El globo del tutorial de bienvenida ya no se sale de la pantalla y
  «Repetir tutorial» lo empieza desde el inicio; instalar la app pasa a
  Configuración.
- Los 401/403 llegan al navegador con cabeceras CORS (antes se veían como
  «Failed to fetch»).
- El resumen de bodega ya no responde error 500.
- El Resumen de bodega ya no falla con error 500 al cargar los movimientos
  recientes.
- Crear empleados cuenta el límite del plan en la misma transacción.
- Referencias de pago repetidas con otro formato («mp 0202») se rechazan, y
  renovar con una solicitud pendiente ya no la borra.
- Las migraciones que reconstruyen tablas funcionan con SQLite 3.26 o superior.
- Las citas cobradas se conservan al cambiar el tipo de negocio.

### Security
- `@grpc/grpc-js` 1.14.7 (vía Firebase) y `websocket-driver` 0.8.3: `npm audit`
  queda sin vulnerabilidades de producción (PEN-09 parcial).
- react-router 7.18.7 corrige sus vulnerabilidades altas (PEN-09 parcial).
- La clave idempotente de una venta queda ligada a su contenido y a su
  usuario (hallazgo P1 #3), y no se anulan ventas de turnos cerrados (P2 #4).
- Cambiar la existencia al editar un producto exige `inventory.adjust`
  (hallazgo P1 #1).
- Informe de hallazgos de seguridad y calidad del 15 de noviembre
  (`docs/security/informe-hallazgos-2026-11-15.md`).
- Contraseñas con PBKDF2-HMAC-SHA256 (310.000 iteraciones y sal por usuario);
  sesiones Bearer de 12 horas guardadas como hash del token.
- Límite de intentos de login por correo y por IP, y de registros por IP.
- CORS limitado a loopback; red local solo con `MANAGER_STOCK_ALLOW_LAN=1`.
- Los links de pago de las suscripciones solo se aceptan si son `https://`,
  tanto en la API como en la página.
- Middleware que autoriza cada petición por rol base, rol personalizado,
  módulo habilitado y estado del negocio.
- Auditoría de dependencias en el CI: bloquea vulnerabilidades críticas de
  producción en npm y cualquier vulnerabilidad conocida en Python. Las
  vulnerabilidades heredadas del prototipo quedan registradas (PEN-09).

### Removed
- Modo escritorio sin conexión (`desktop.ts` y sus pruebas): la app trabaja
  siempre contra el servidor (cierra PEN-16).
- Plan Gratis. Un negocio sin plan vigente queda en solo lectura; el plan
  Emprendedor incluye 1 mes de prueba gratis (una vez por negocio y por pagador).
- Del prototipo no pasan la app de escritorio (Electron) ni el resolvedor de
  assets de Figma Make, que no se usaba.
