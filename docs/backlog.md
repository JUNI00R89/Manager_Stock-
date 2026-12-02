# Backlog y trazabilidad de requisitos

Fuente de los requisitos: los documentos del proyecto *Alcance y
especificación de requisitos* e *Historias de usuario, casos de uso y UML*
(Word, fuera del repositorio). Aquí se registra **dónde se implementa y se
prueba cada requisito en el repositorio oficial**.

Estados: **Hecho** (mezclado en `main` con prueba o verificación) ·
**En revisión** (en una rama con PR abierto o por abrir) · **Parcial** ·
**Pendiente** (llega en una etapa futura).

Sprints: ver [`docs/sprints/`](sprints/README.md). Etapas:
[`docs/plan-etapas.md`](plan-etapas.md). Evidencias:
[`docs/evidence/README.md`](evidence/README.md).

## Épicas

| Épica | Nombre | Etapas | Sprint | Estado |
|---|---|---|---|---|
| EP-01 | Cuenta y suscripción | 2, 4, 11 | R1, R5 | Parcial: cuenta, planes y panel de la plataforma hechos (#22, #23); prueba de integración en revisión (`feat/plataforma-integracion`) |
| EP-02 | Configuración del negocio | 3 | R1 | Hecho |
| EP-03 | Dashboard y notificaciones | 3, 6 | R1, R2 | En revisión: dashboard hecho; alertas en la etapa 6 |
| EP-04 | Punto de venta (POS) | 6 | R2 | En revisión |
| EP-05 | Ventas | 6 | R2 | En revisión |
| EP-06 | Productos y proveedores | 5, 7 | R2, R3 | Parcial: productos hechos; proveedores en la etapa 7 |
| EP-07 | Traslados, conteo y sucursales | 7 | R3 | Pendiente |
| EP-08 | Escáner de códigos | 6 | R2 | En revisión |
| EP-09 | Restaurante | 8 | R3 | En revisión (Firebase aplazado, PEN-32) |
| EP-10 | Hotel | 9 | R4 | En revisión |
| EP-11 | Bodega | 7 | R3 | Pendiente |
| EP-12 | Servicios con citas | 10 | R4 | En revisión |
| EP-13 | Usuarios y roles | 2, 3 | R1 | Hecho |

## Requisitos funcionales

| RF | Requisito | Prioridad | Épica | Etapa | Sprint | PR / rama | Evidencia | Estado |
|---|---|---|---|---|---|---|---|---|
| RF-01 | Autenticación | Must | EP-01 | 2 | R1 | #3 | EV-004, EV-009 | Hecho |
| RF-02 | Asistente de configuración | Must | EP-02 | 3 | R1 | #4 | EV-008, EV-009 | Hecho (PEN-18: revisión manual del asistente) |
| RF-03 | Apertura y cierre de turnos | Must | EP-04 | 6 | R2 | `feat/ventas-caja` | EV-020, EV-023 | En revisión |
| RF-04 | Búsqueda y filtro POS | Must | EP-04 | 6 | R2 | `feat/ventas-caja` | EV-023 | En revisión |
| RF-05 | Descuentos y pago dividido | Must | EP-04 | 6 | R2 | `feat/ventas-caja` | EV-020 | En revisión |
| RF-06 | Emisión de comprobantes | Must | EP-04 | 6 | R2 | `feat/ventas-caja` | EV-023 | En revisión: detalle de venta; la factura electrónica ante la DIAN no se emite (`docs/facturacion-colombia.md`) |
| RF-07 | Gestión de catálogo | Must | EP-06 | 5 | R2 | #9 | EV-017, EV-018, EV-019 | Hecho |
| RF-08 | Control de stock mínimo | Must | EP-06 | 5, 6 | R2 | #9, `feat/ventas-caja` | EV-017, EV-023 | En revisión: alerta en productos hecha; centro de alertas en la etapa 6 |
| RF-09 | Gestión de proveedores | Should | EP-06 | 7 | R3 | — | — | Pendiente |
| RF-10 | Traslados entre sucursales | Should | EP-07 | 7 | R3 | — | — | Pendiente |
| RF-11 | Escáner por cámara y USB | Must | EP-08 | 6 | R2 | `feat/ventas-caja` | EV-023 | En revisión (PEN-22: librería desde CDN) |
| RF-12 | Comandas de cocina | Should | EP-09 | 8 | R3 | `feat/restaurante` | EV-036, EV-038 | En revisión |
| RF-13 | Gestión de mesas | Should | EP-09 | 8 | R3 | `feat/restaurante` | EV-036, EV-038 | En revisión |
| RF-14 | Control de habitaciones | Should | EP-10 | 9 | R4 | `feat/hotel` | EV-039, EV-040, EV-041 | En revisión |
| RF-15 | Limpieza de hotel | Could | EP-10 | 9 | R4 | `feat/hotel` | EV-040, EV-041 | En revisión |
| RF-16 | Ubicaciones y lotes | Should | EP-11 | 7 | R3 | — | — | Pendiente |
| RF-17 | Agenda de citas | Should | EP-12 | 10 | R4 | `feat/servicios-citas` | EV-042, EV-043, EV-044 | En revisión |
| RF-18 | Ficha de cliente | Should | EP-12 | 6, 10 | R2, R4 | `feat/ventas-caja` | EV-021 | Parcial: clientes con historial de compras en la etapa 6; visitas e inasistencias en la etapa 10 |
| RF-19 | Control de acceso RBAC | Must | EP-13 | 2, 3 (cada módulo amplía) | R1 | #3, #4, #7 | EV-005, EV-008, EV-018 | Hecho; se amplía con cada módulo |
| RF-20 | Registro de auditoría | Should | EP-13 | 2, 3 | R1 | #3, #4 | EV-005, EV-009 | Hecho |

## Requisitos no funcionales (ISO/IEC 25010)

| RNF | Atributo | Criterio | Cómo se verifica en el repositorio | Estado |
|---|---|---|---|---|
| RNF-01 | Rendimiento | Vistas en ≤ 2,0 s | Sin medición todavía; el paquete JS supera 500 kB (PEN-17) | Pendiente de medir (etapa 12) |
| RNF-02 | Rendimiento | Escáner ≤ 300 ms de lectura a carrito | Sin medición | Pendiente de medir (etapa 12) |
| RNF-03 | Usabilidad | Responsivo de 320 px a 4K | Revisión manual pendiente | Pendiente (etapa 12) |
| RNF-04 | Usabilidad | Retroalimentación visual en las acciones | Avisos (Sonner) observados en EV-009, EV-019 y EV-023 | Parcial: verificación manual por módulo |
| RNF-05 | Seguridad | Rutas y endpoints protegidos por permisos | Middleware y pruebas (`test_business_core`, `test_catalog_stock_permission`, `test_return_permissions`, `permissions.test.ts`) | Cumple en lo portado |
| RNF-06 | Seguridad | Sesión por token y límite de intentos (HTTP 429) | `test_auth_security.py` (EV-004) | Cumple |
| RNF-07 | Portabilidad | Chrome, Firefox y Edge sin fallas | Sin prueba en varios navegadores | Pendiente (etapa 12) |
| RNF-08 | Mantenibilidad | TypeScript modular y build sin errores | CI: `typecheck` y `build` (EV-015) | Cumple |
| RNF-09 | Mantenibilidad | Componentes Radix / shadcn | `src/app/components/ui/` | Cumple (inspección) |
| RNF-10 | Accesibilidad | WCAG 2.1 AA | Sin evaluación | Pendiente (etapa 12) |
| RNF-11 | Fiabilidad | Sin pantalla blanca ante errores | `AppErrorBoundary` y error por ruta (etapa 3) | Implementado; sin prueba dedicada |
| RNF-12 | Privacidad | Solo datos ficticios (Ley 1581 de 2012) | `.gitignore` excluye bases y `.env`; datos demo en la etapa 11 | Cumple en el repositorio |

## Trabajo fuera de los requisitos originales

| Elemento | Origen | Rama / PR | Estado |
|---|---|---|---|
| Solicitud de plantillas a medida con cotización | Propuesta de Fabián Marín Montoya | `feat/solicitud-plantilla-a-medida` | En revisión (sin mezclar por decisión del equipo) |
| Migraciones numeradas y respaldos automáticos (ADR-004) | Sincronización con el prototipo | #7 | Hecho |
| Informe de hallazgos de seguridad | Revisión técnica del 15/11/2026 | #7 | Hecho; correcciones por etapa |
