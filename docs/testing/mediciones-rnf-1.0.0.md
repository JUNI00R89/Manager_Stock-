# Mediciones de requisitos no funcionales — versión 1.0.0

Fecha: 08/12/2026. Equipo: el portátil de desarrollo de Frank (Windows 10, poca
memoria). Las cifras sirven para comparar versiones, no como promesa de lo que
verá un cliente por internet (PEN-46).

## Cómo se midió

- App compilada (`vite build`) servida por la propia API (`uvicorn` con
  `MANAGER_STOCK_FRONTEND_DIST`), en `127.0.0.1`, sobre una base nueva con los
  datos de demostración (`scripts/seed_demo_data.py --allow-demo-data`).
- Sesión del propietario del negocio de demostración de tienda.
- Navegador integrado (Chromium) para RNF-01, 02, 03 y 10; Microsoft Edge 158
  instalado en el equipo, controlado con Playwright, para RNF-07.
- «Lista» = cuando termina de llegar el último archivo o respuesta de la API
  que pide la vista (`performance` del navegador), no solo el HTML.

## Resultados

### RNF-01 — Vistas en ≤ 2,0 s

| Vista | Lista (ms) |
|---|---|
| `/dashboard`, primera visita sin caché | 3267 |
| `/dashboard`, con la app ya cargada (dos mediciones) | 527 y 387 |
| `/pos` | 608 |
| `/products` | 488 |
| `/sales` | 345 |
| `/reports` | 454 |
| `/customers` | 518 |
| `/notifications` | 317 |
| `/settings` | 424 |

Ninguna vista mostró la pantalla de error. **Parcial:** con la app cargada
todas las vistas quedan bajo 0,7 s; la primera visita supera los 2 s porque
descarga el paquete JS completo (PEN-17).

### RNF-02 — Escáner ≤ 300 ms de la lectura al carrito

En `/pos`, sin cursor en ningún campo, se simuló el lector Bluetooth: las teclas
del SKU `DEMO-RET-001` cada 36 ms (el ritmo medido del lector) y Enter. Se midió
desde el Enter hasta que la pantalla cambia.

| Lecturas | Mediana | Máximo | Añadidas al carrito |
|---|---|---|---|
| 10 | 9 ms | 23 ms | 10 de 10 |

**Cumple.** No incluye lo que tarda el enlace Bluetooth en entregar las teclas.

### RNF-03 — Responsivo de 320 px a 4K

Se comparó el ancho del documento con el de la ventana (`scrollWidth` frente a
`clientWidth`) para ver si hay desplazamiento horizontal.

| Ancho | Vistas | Desborde horizontal |
|---|---|---|
| 320 px | dashboard, POS, productos, ventas, reportes, configuración | Ninguno |
| 3840 px (4K) | dashboard, POS, productos, reportes | Ninguno |

**Cumple** en las vistas medidas. Las pantallas del móvil se corrigieron en el
prototipo después de esta versión (rejillas de una columna, barra del carrito).

### RNF-07 — Chrome, Firefox y Edge

| Navegador | Vistas | Resultado |
|---|---|---|
| Chromium (navegador integrado) | las nueve de RNF-01 | Sin errores |
| Microsoft Edge 158 | dashboard, POS, productos, ventas, reportes, clientes, configuración | Sin errores de JavaScript ni pantallas de error |
| Firefox | — | No probado: no estaba instalado |

**Parcial** (PEN-46).

### RNF-10 — WCAG 2.1 AA

Comprobación propia en el navegador sobre ocho vistas: idioma del documento,
encabezado principal, botones y enlaces sin nombre accesible, campos sin
etiqueta e imágenes sin `alt`.

| Hallazgo | Corrección en la 1.0.0 |
|---|---|
| Buscador del POS sin etiqueta (solo marcador de posición) | `aria-label` «Buscar producto o escanear código» |
| Nombre libre del cliente en el POS sin etiqueta | `aria-label` «Nombre del cliente (opcional)» |
| Buscador de Productos sin etiqueta | `aria-label` «Buscar producto» |
| `/pos` y `/settings` sin `h1` | Sin corregir: el título de la vista no es un `h1` |

El documento declara `lang="es"`; no hay imágenes sin `alt` ni botones sin
nombre. **Parcial:** no se usó axe ni lector de pantalla y no se midió el
contraste (PEN-46).
