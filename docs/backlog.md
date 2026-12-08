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
| EP-01 | Cuenta y suscripción | 2, 4, 11 | R1, R5 | Hecho (#3, #5, #15, #22 a #25, #32) |
| EP-02 | Configuración del negocio | 3 | R1 | Hecho |
| EP-03 | Dashboard y notificaciones | 3, 6 | R1, R2 | Hecho (#4, #12) |
| EP-04 | Punto de venta (POS) | 6 | R2 | Hecho (#12) |
| EP-05 | Ventas | 6 | R2 | Hecho (#12) |
| EP-06 | Productos y proveedores | 5, 7 | R2, R3 | Hecho (#9, #13) |
| EP-07 | Traslados, conteo y sucursales | 7 | R3 | Parcial (#13): traslados y conteos entre ubicaciones del negocio; no hay sucursales como entidad aparte |
| EP-08 | Escáner de códigos | 6 | R2 | Hecho (#12, #29 a #31); app Android del lector Bluetooth en la 1.0.0 |
| EP-09 | Restaurante | 8 | R3 | Hecho (#17, #18); Firebase aplazado (PEN-32) |
| EP-10 | Hotel | 9 | R4 | Hecho (#19) |
| EP-11 | Bodega | 7 | R3 | Hecho (#13); parte sin pruebas automáticas propias (PEN-26) |
| EP-12 | Servicios con citas | 10 | R4 | Hecho (#20) |
| EP-13 | Usuarios y roles | 2, 3 | R1 | Hecho |

## Requisitos funcionales

| RF | Requisito | Prioridad | Épica | Etapa | Sprint | PR / rama | Evidencia | Estado |
|---|---|---|---|---|---|---|---|---|
| RF-01 | Autenticación | Must | EP-01 | 2 | R1 | #3 | EV-004, EV-009 | Hecho |
| RF-02 | Asistente de configuración | Must | EP-02 | 3 | R1 | #4 | EV-008, EV-009 | Hecho (PEN-18: revisión manual del asistente) |
| RF-03 | Apertura y cierre de turnos | Must | EP-04 | 6 | R2 | #12 | EV-020, EV-023 | Hecho |
| RF-04 | Búsqueda y filtro POS | Must | EP-04 | 6 | R2 | #12 | EV-023 | Hecho |
| RF-05 | Descuentos y pago dividido | Must | EP-04 | 6 | R2 | #12 | EV-020 | Hecho |
| RF-06 | Emisión de comprobantes | Must | EP-04 | 6 | R2 | #12 | EV-023 | Hecho: detalle y comprobante de venta; la factura electrónica ante la DIAN no se emite (`docs/facturacion-colombia.md`) |
| RF-07 | Gestión de catálogo | Must | EP-06 | 5 | R2 | #9 | EV-017, EV-018, EV-019 | Hecho |
| RF-08 | Control de stock mínimo | Must | EP-06 | 5, 6 | R2 | #9, #12 | EV-017, EV-023 | Hecho |
| RF-09 | Gestión de proveedores | Should | EP-06 | 7 | R3 | #13 | EV-024, EV-027 | Hecho |
| RF-10 | Traslados entre sucursales | Should | EP-07 | 7 | R3 | #13 | EV-027 | Parcial: traslados entre ubicaciones del mismo negocio; no hay sucursales como entidad aparte |
| RF-11 | Escáner por cámara y USB | Must | EP-08 | 6 | R2 | #12, #25, #29 a #31 | EV-023, EV-055, EV-057 | Hecho; también lector Bluetooth (EV-056) |
| RF-12 | Comandas de cocina | Should | EP-09 | 8 | R3 | #17, #18 | EV-036, EV-038 | Hecho |
| RF-13 | Gestión de mesas | Should | EP-09 | 8 | R3 | #17, #18 | EV-036, EV-038 | Hecho |
| RF-14 | Control de habitaciones | Should | EP-10 | 9 | R4 | #19 | EV-039, EV-040, EV-041 | Hecho |
| RF-15 | Limpieza de hotel | Could | EP-10 | 9 | R4 | #19 | EV-040, EV-041 | Hecho |
| RF-16 | Ubicaciones y lotes | Should | EP-11 | 7 | R3 | #13 | EV-027 | Hecho (PEN-26: sin pruebas automáticas propias) |
| RF-17 | Agenda de citas | Should | EP-12 | 10 | R4 | #20 | EV-042, EV-043, EV-044 | Hecho |
| RF-18 | Ficha de cliente | Should | EP-12 | 6, 10 | R2, R4 | #12, #20 | EV-021, EV-042 | Parcial: la ficha muestra el historial de compras; las citas y las inasistencias se registran en la agenda, no en la ficha |
| RF-19 | Control de acceso RBAC | Must | EP-13 | 2, 3 (cada módulo amplía) | R1 | #3, #4, #7 | EV-005, EV-008, EV-018 | Hecho; se amplía con cada módulo |
| RF-20 | Registro de auditoría | Should | EP-13 | 2, 3 | R1 | #3, #4 | EV-005, EV-009 | Hecho |

## Requisitos no funcionales (ISO/IEC 25010)

| RNF | Atributo | Criterio | Cómo se verifica en el repositorio | Estado |
|---|---|---|---|---|
| RNF-01 | Rendimiento | Vistas en ≤ 2,0 s | `docs/testing/mediciones-rnf-1.0.0.md` (EV-057): con la app cargada, 0,3 a 0,6 s; primera visita sin caché, 3,3 s (PEN-17) | Parcial |
| RNF-02 | Rendimiento | Escáner ≤ 300 ms de lectura a carrito | EV-057: mediana 9 ms, máximo 23 ms en 10 lecturas | Cumple |
| RNF-03 | Usabilidad | Responsivo de 320 px a 4K | EV-057: sin desborde horizontal a 320 px ni a 3840 px | Cumple en las vistas medidas |
| RNF-04 | Usabilidad | Retroalimentación visual en las acciones | Avisos (Sonner) observados en EV-009, EV-019 y EV-023 | Parcial: verificación manual por módulo |
| RNF-05 | Seguridad | Rutas y endpoints protegidos por permisos | Middleware y pruebas (`test_business_core`, `test_catalog_stock_permission`, `test_return_permissions`, `permissions.test.ts`) | Cumple en lo portado |
| RNF-06 | Seguridad | Sesión por token y límite de intentos (HTTP 429) | `test_auth_security.py` (EV-004) | Cumple |
| RNF-07 | Portabilidad | Chrome, Firefox y Edge sin fallas | EV-057: Chromium y Edge 158 sin errores; Firefox no probado (PEN-46) | Parcial |
| RNF-08 | Mantenibilidad | TypeScript modular y build sin errores | CI: `typecheck` y `build` (EV-015) | Cumple |
| RNF-09 | Mantenibilidad | Componentes Radix / shadcn | `src/app/components/ui/` | Cumple (inspección) |
| RNF-10 | Accesibilidad | WCAG 2.1 AA | EV-057: revisión básica de ocho vistas y tres campos corregidos; sin axe, lector de pantalla ni contraste (PEN-46) | Parcial |
| RNF-11 | Fiabilidad | Sin pantalla blanca ante errores | `AppErrorBoundary` y error por ruta (etapa 3) | Implementado; sin prueba dedicada |
| RNF-12 | Privacidad | Solo datos ficticios (Ley 1581 de 2012) | `.gitignore` excluye bases y `.env`; datos demo en la etapa 11 (EV-048) | Cumple en el repositorio (PEN-40: términos en borrador) |

## Trabajo fuera de los requisitos originales

| Elemento | Origen | Rama / PR | Estado |
|---|---|---|---|
| Solicitud de plantillas a medida con cotización | Propuesta de Fabián Marín Montoya | `feat/solicitud-plantilla-a-medida` (PR #10) | Sin mezclar: queda para la versión 1.1 |
| App Android del lector Bluetooth (`lector-bluetooth/`) | Prototipo, según ADR-006 | `feat/lector-bluetooth-android` | Entra en la 1.0.0 (EV-056) |
| Migraciones numeradas y respaldos automáticos (ADR-004) | Sincronización con el prototipo | #7 | Hecho |
| Informe de hallazgos de seguridad | Revisión técnica del 15/11/2026 | #7 | Hecho; correcciones por etapa |
