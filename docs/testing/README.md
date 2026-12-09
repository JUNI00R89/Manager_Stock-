# Pruebas

Estrategia, comandos y resultados de las pruebas automatizadas y manuales.

| Suite | Comando | Ubicación |
|---|---|---|
| Backend (pytest) | `.venv\Scripts\python.exe -m pytest` | `backend/tests/` |
| Frontend (Vitest) | `npm test` | `src/**/*.test.ts(x)` |
| Build | `npm run build` | — |
| Formato | `npm run format:check` | `src/**/*.{ts,tsx}` |
| Tipos | `npm run typecheck` | `tsconfig.json` |

## Integración continua

El workflow [`CI`](../../.github/workflows/ci.yml) corre en cada pull request
y en cada push a `main`, en Ubuntu con Node 24 y Python 3.13:

| Trabajo | Pasos | Bloquea el merge si falla |
|---|---|---|
| Frontend | `npm ci` → `npm test` → `npm run build` → `npm audit --omit=dev --audit-level=critical` | Sí |
| Frontend | `npm audit` completo (informe) | No |
| Backend | `pip install -r backend/requirements-dev.txt` → esquema de PostgreSQL al día → contrato OpenAPI al día → `pytest` → `pip-audit` | Sí |
| Backend sobre PostgreSQL | `pytest` con `MANAGER_STOCK_TEST_POSTGRES` contra PostgreSQL 17 | Sí |

Las pruebas de navegador (`*_browser.py`) y las de Firebase no corren en el CI
(ver `docs/pendientes.md`).

## Pruebas del backend por módulo

Cada `test_*.py` es un script que usa su propia base SQLite temporal;
`backend/tests/conftest.py` los ejecuta con pytest, cada uno en su proceso.

| Archivo | Cubre | Etapa |
|---|---|---|
| `test_auth_security.py` | Límites de login y registro, concurrencia, CORS, purga de sesiones | 2 |
| `test_business_core.py` | Configuración, dashboard, bitácora, empleados, roles, permisos, cambio de tipo, logout | 2 |
| `test_support_owner.py` | Negocio suspendido, caso y mensajes de soporte | 2 |
| `test_colombia_time.py` | Las fechas se guardan en hora de Colombia | 4b |
| `test_user_plan_limit.py` | El límite de usuarios del plan se revisa en la misma transacción | 4b |
| `test_backup_copy.py` | Copias verificadas, en Windows, con filas huérfanas antiguas, sin enlaces duros e historial acotado | 4b |
| `test_product_images.py` | Fotos de producto: carga, tamaño, formato y borrado | 5 |
| `test_catalog_stock_permission.py` | `catalog.edit` no cambia existencias (hallazgo P1 #1) | 5 |
| `test_product_import_parse.py` | Lectura de Excel y CSV para importar productos | 5 |
| `test_product_import.py` | Vista previa e importación de productos | 5 |
| `test_sku_auto.py` | SKU generado por categoría cuando viene vacío | 5 |
| `test_cash_sessions.py` | Turnos de caja: apertura, ventas del cajero y cierre | 6 |
| `test_custom_roles.py` | Roles personalizados en ventas | 6 |
| `test_flow_sale_cash_report.py` | Flujo completo: abrir caja, vender, stock, cierre cuadrado y panel | 6 |
| `test_pagos_locales.py` | Pagos con Nequi, Daviplata, Bre-B y referencia | 6 |
| `test_return_permissions.py` | Las devoluciones exigen `sales.cancel` | 6 |
| `test_commerce.py` | Clientes, borradores de facturación y devoluciones | 6 |
| `test_cashier_customers.py` | Qué puede hacer el cajero con los clientes | 6 |
| `test_sales_review_findings.py` | Idempotencia de ventas y anulación en turno cerrado (hallazgos #3 y #4) | 6 |
| `test_inventory_cost.py` | Costo promedio ponderado en entradas y órdenes de compra | 7 |
| `test_business_type_cleanup.py` | Limpieza al cambiar el tipo de negocio con ubicaciones en uso | 7 |
| `test_inventory_overview.py` | Resumen de bodega con movimientos recientes y validación de `offset` | 7 |
| `test_subscriptions.py` | Solicitud, confirmación, renovación anticipada y mensual, referencias duplicadas, vencimientos, cancelación y links de pago | 4 |

## Pruebas del frontend

Vitest con jsdom (`src/**/*.test.ts(x)`), configuración en `vitest.config.ts`
y `src/test/setup.ts`.

| Archivo | Cubre | Etapa |
|---|---|---|
| `components/ui/{badge,button}.test.tsx` | Componentes base | 3 |
| `context/DesignModeContext.test.tsx` | Cambio de diseño editorial/clásico | 3 |
| `security/permissions.test.ts` | Acceso a rutas por rol, módulo y permisos | 3 |
| `services/dataService.test.ts` | Cliente de la API y mensajes de error | 3 |
| `services/desktopSubscriptions.test.ts` | Suscripciones en modo escritorio | 3 |
| `pages/BusinessSetup.test.tsx` | Asistente de configuración inicial | 3 |
| `services/desktopAccounts.test.ts` | Estado de cuenta y roles en modo escritorio | 4b |
| `utils/restaurantStorage.test.ts` | Almacenamiento local por negocio | 4b |
| `components/ImportProductsDialog.test.tsx` | Diálogo para importar productos | 5 |
| `utils/{csv,paymentLabel,quickCash}.test.ts` | Exportar CSV, etiquetas de pago y billetes rápidos | 6 |
| `pages/warehouse/shared.test.ts` | Utilidades compartidas de las pantallas de bodega | 7 |
| `pages/Subscription.test.ts` | Solo se aceptan links de pago https | 4 |
| `pages/secureContext.test.ts` | Ninguna página usa `crypto.randomUUID()` directo (red local sin HTTPS) | 3 |
| `utils/*.test.ts` | Errores, notificaciones, formato COP, imágenes, pronóstico de ingresos, riesgo de productos | 3 |

## Verificación manual de la etapa 3

Backend (`uvicorn`, base temporal) y Vite en local. Recorrido: registro →
configuración inicial → dashboard → configuración → usuarios y roles →
bitácora → ruta no portada (404) → cierre e inicio de sesión. Resultado: todo
funciona; el dashboard muestra el aviso de PEN-14.

## Pruebas agregadas en la Sincronización 2

| Archivo | Cubre |
|---|---|
| `test_legacy_users_table.py` | La migración 012 quita la tabla `users` antigua sin afectar las cuentas |
| `test_backup_restore.py` | Restaurar una copia en una base nueva, con fotos; rechazo de copias alteradas |
| `test_cors_errors.py` | Los 401/403 llevan cabeceras CORS |
| `test_password_sessions.py` | Cambiar contraseña, restablecer la de empleados y cerrar sesiones |
| `test_nav_preferences.py` | Preferencias del menú por usuario |
| `test_superadmin_bootstrap.py` | SUPERADMIN desde variables de entorno, sin duplicar |
| `test_customer_credit.py` | Fiado: cupo, abonos y devoluciones |
| `test_inventory_locations.py` | Ubicaciones por defecto protegidas y stock negativo con permiso propio |
| Frontend | `BarcodeScanner`, `ResetPasswordDialog`, `Account`, `Locations`, `productOptions`, `abonoReceipt`, `productLookup`, `salesSummary`, `themeWave`, `installedApp`, `desktopConnected` |

## Pruebas agregadas en la etapa 8 (restaurante)

| Archivo | Cubre |
|---|---|
| `test_checkout_regressions.py` | Cobro de pedidos: reintento, reversión, rollback, aislamiento entre negocios y unidades discretas |
| `test_product_options.py` | Adicionales en pedidos y ventas: reglas, precio, ingredientes y foto de lo elegido |
| Frontend | `restaurantOrdersService`, `orderCart`, `PaymentFields`, `DeliverPaymentDialog` |

## Pruebas agregadas en la etapa 9 (hotel)

| Archivo | Cubre |
|---|---|
| `test_hotel_charges.py` | Consumos a la habitación, inventario, reintento, cancelación, cierre y aislamiento |
| `test_hotel_payments.py` | Abonos parciales, medios de pago, caja, recibo inmutable y permisos |
| `test_hotel_schedule_refunds.py` | Mover reservas, cruces, reservas y devoluciones concurrentes, ingresos y zona horaria |
| `test_restaurant_hotel_regressions.py` | Pedidos compartidos, transiciones en conflicto, limpieza persistida |
| `test_hotel_browser.py` | De navegador (Playwright); solo con `MANAGER_STOCK_E2E=1` (`test_hotel_local_browser.py` se retiró con el modo escritorio) |

## Pruebas agregadas en la etapa 10 (servicios y citas)

| Archivo | Cubre |
|---|---|
| `test_services_appointments.py` | Horario del profesional al crear y editar; cobro único de la cita como venta |
| `test_operations.py` | Cobro de servicios, disponibilidad y tiempo entre citas, reprogramación, caja, conteos revisados y restauración |
| `test_revision_tecnica.py` | Hallazgos de seguridad #1, #2 y #3 del informe del 15/11/2026 |

## Pruebas agregadas en la etapa 11, parte 1 (plataforma)

| Archivo | Cubre |
|---|---|
| `scripts/test_permissions.cjs` | Rutas permitidas por tipo de negocio y módulos activos, roles personalizados y acciones de empleados |
| `scripts/test_sale_metrics.cjs` | Total neto, ingresos y costo de ventas con devoluciones y descuentos; ventas anuladas; celdas CSV sin fórmulas |

Se corren con `node scripts/test_permissions.cjs` y `node scripts/test_sale_metrics.cjs`
(necesitan `npm ci`, porque compilan el código TypeScript con `typescript`). La CI las
corre después del build.

## Pruebas agregadas en la etapa 11, parte 2 (integración y demostración)

| Archivo | Cubre |
|---|---|
| `test_sales_api.py` | Prueba de integración completa sobre una base temporal (ver EV-047) |
| `test_edit_catalogs.py` | Edición de habitaciones, servicios, profesionales y proveedores, solo dentro del propio negocio |
| `test_commerce_browser.py` | De navegador (Playwright): clientes, POS, carritos guardados y devoluciones; solo con `MANAGER_STOCK_E2E=1` (PEN-36) |

Datos de demostración en una base de desarrollo:

```
python scripts/seed_demo_data.py --allow-demo-data --db backend/data/manager_stock_demo.db
python scripts/seed_hotel_demo_data.py --allow-demo-data --db backend/data/manager_stock_demo.db
python scripts/seed_fake_sales_products.py --allow-demo-data --db backend/data/manager_stock_demo.db
```

El primero escribe las cuentas en `docs/USUARIOS_DE_PRUEBA.md` (ignorado por git) y
activa el plan Empresarial por un año en cada negocio demo que aún no tenga suscripción.

## Pruebas agregadas en la Sincronización 3

| Archivo | Cubre |
|---|---|
| `test_registro_sesion.py` | Contraseñas seguras al registrar y cambiar, cuentas antiguas que siguen entrando, términos, sesión de 12 h o 30 días y renovación con el uso |
| `test_offline_sales.py` | Ventas hechas sin conexión: hora real, sin duplicarse, stock negativo marcado; fiado, tarjeta y sin caja esperan a tener internet |
| `test_postgres_compat.py` | Traducción del SQL de SQLite a PostgreSQL |
| `passwordRules.test.ts`, `Register.test.tsx`, `SessionGuards.test.tsx` | Requisitos de contraseña, registro con términos y aviso antes del cierre de sesión |
| `offlineSales.test.ts`, `WelcomeTour.test.tsx` | Cola de ventas sin conexión y tutorial de bienvenida |

## Pruebas agregadas en la Sincronización 4

| Archivo | Cubre |
|---|---|
| `test_aislamiento_negocios.py` | Recorre todas las rutas de la API con el usuario de otro negocio: ninguna deja ver ni cambiar datos ajenos |
| `test_empleado_por_negocio.py` | Un empleado solo trabaja en los negocios donde está asignado |
| `test_operaciones_reenviadas.py` | Una operación reenviada con la misma `Idempotency-Key` se aplica una sola vez y devuelve la misma respuesta |
| `offlineQueue.test.ts`, `savedReads.test.ts`, `offlineSales.test.ts` | Cola de operaciones sin conexión y pantallas con los últimos datos guardados |
| `installApp.test.ts`, `InstallApp.test.tsx`, `Downloads.test.tsx` | Botón para instalar la app web |
| `chosenPlan.test.ts`, `Subscription.test.tsx`, `Register.test.tsx` | El plan elegido en la página de inicio llega hasta la suscripción |
| `Notifications.test.tsx`, `Notifications.partial.test.tsx`, `reportChart.test.ts` | Alertas y gráficos de reportes |
| `restaurantPedidosRepository.test.ts`, `sharedPedidosRepository.test.ts` | Pedidos del restaurante sin Firebase cargado |

## Pruebas agregadas en la Sincronización 5

| Archivo | Cubre |
|---|---|
| `scanCode.test.ts` | Encuentra el producto por código (tal cual, con ceros), SKU o códigos adicionales; EAN-13 leído como UPC-A |
| `useScannerKeys.test.tsx` | Distingue el lector del teclado, también con el retraso de un lector Bluetooth |
| `ScanField.test.tsx`, `scanLines.test.ts` | Campo de escaneo y líneas escaneadas en las pantallas de bodega |
| `barcodeLabel.test.ts`, `printLabels.test.ts` | Las etiquetas EAN-13 y Code 128 se leen con el mismo código que tiene guardado el producto |
| `WelcomeTour.position.test.ts`, `Account.test.tsx` | El globo del tutorial no se sale de la pantalla; repetir el tutorial desde Mi cuenta |
| `test_operations.py` | La revisión de conteos devuelve el `barcode` de cada producto |

Para correr el backend sobre PostgreSQL (una base nueva por prueba; la CI lo
hace con PostgreSQL 17):

```
$env:MANAGER_STOCK_TEST_POSTGRES = "postgresql://usuario:clave@localhost:5432"
.venv\Scripts\python.exe -m pytest -q
```

Tras agregar una migración: `python scripts/generate_postgres_schema.py`.

## Pruebas agregadas con los arreglos del recorrido (08/12/2026)

| Archivo | Cubre |
|---|---|
| `test_inventory_locations.py` (ampliada) | Con el stock negativo apagado, ni el dueño puede sacar más de lo que hay (409); al encenderlo, la misma salida pasa |
| `Appointments.test.tsx` | La agenda va a la semana siguiente, la cita se abre con Enter, el detalle se cierra con «Cerrar» y «Hoy» vuelve a la semana actual |

## Pruebas agregadas con el QR del afiche y la pantalla de mesero (09/12/2026)

| Archivo | Cubre |
|---|---|
| `test_inventory_transfers.py` | Crear, enviar y recibir un traslado sin perder existencias; la lista de traslados responde; el nombre de la ubicación aparece en su etiqueta |
| `test_qr_afiche.py` | `/api/public/qr/afiche` responde sin sesión y un código que no existe da 404; sin sesión no se cambia el destino; el SUPERADMIN lo cambia a un link `https://` o a un camino de la web; se rechazan destinos inválidos o que mandan a otro QR |
| `test_waiter_screen.py` | Pantalla de cada empleado solo en negocios de comidas; el rol Mesero se crea una vez (o se marca uno propio con ese nombre), tiene pedidos sin caja y no se borra; con ese rol se ven el menú, sus opciones y las mesas, pero no se cobra |
| `test_restaurant_staff.py` | Personal del restaurante con PIN cifrado (nunca se devuelve), verificación del PIN, ajustes del restaurante y del menú en el servidor con permisos por rol, y otro negocio no ve ni edita ese personal |
| `test_aislamiento_negocios.py` (ampliada) | Las rutas nuevas no dejan ver datos de otro negocio; `code` y `key` se prueban con un valor fijo |
| `QrRedirect.test.tsx` | El QR lleva a una página de la web o a un link externo, y si el servidor no responde abre la principal |
| `QrLinksPanel.test.tsx` | El panel muestra el destino y guarda uno nuevo; avisa antes de enviar uno que el servidor rechazaría |
| `SharedWaiterGate.test.tsx` | La pantalla compartida pregunta quién toma el pedido, pide el PIN y se bloquea tras 3 minutos sin uso |
| `UsersRoles.test.tsx` | Elegir el rol Mesero pone la pantalla de mesero; el rol no se elimina; en una tienda no aparece la pantalla |
| `restaurantServerSync.test.ts` | El personal, el PIN y los nombres de mesa se leen y guardan en el servidor |

## Mediciones de la versión 1.0.0

Tiempos de las vistas, lector, anchos de 320 px a 4K, navegadores y
accesibilidad básica: [`mediciones-rnf-1.0.0.md`](mediciones-rnf-1.0.0.md).
