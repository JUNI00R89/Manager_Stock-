# Pendientes, defectos conocidos y limitaciones

Registro de lo que se conoce del prototipo y no se corrige al portarlo
(regla: se porta tal cual; las correcciones se deciden aparte y entran por
`fix/`). Cada etapa agrega o cierra filas.

| ID | Tipo | Descripción | Módulo | Detectado en | Estado |
|---|---|---|---|---|---|
| PEN-01 | Limitación | `backend/requirements*.txt` usa rangos de versión; no hay lockfile de Python como pide la guía (§3). | Configuración | Etapa 0 | Abierto |
| PEN-02 | Defecto | No existe edición (PUT) para habitaciones, servicios, profesionales y proveedores. | Hotel, servicios, inventario | Auditoría del prototipo | Abierto |
| PEN-03 | Defecto | Formatos mixtos de `created_at` en ventas. | Ventas | Auditoría del prototipo | Abierto |
| PEN-04 | Limitación | El esquema se crea desde código (`schema.sql` + migraciones en `backend/core/schema.py`), no con migraciones numeradas. | Base de datos | Etapa 0 | Abierto (decisión en ADR-003) |
| PEN-05 | Limitación | Módulos sin prueba propia en el prototipo: conteos, traslados y reportes de inventario, mesas; recetas, plataforma, soporte y dashboard solo se prueban en la integración final. | Varios | Análisis previo | Abierto |
| PEN-06 | Limitación | Las pruebas de Firebase (reglas y funciones) requieren emuladores y Java; las de navegador del hotel requieren Playwright y la app en marcha. No corren en el CI por defecto. | Restaurante, hotel | Análisis previo | Abierto |
| PEN-07 | Limitación | La app de escritorio (Electron) queda aplazada y fuera de este repositorio. | Escritorio | Etapa 0 | Aplazado |
| PEN-08 | Limitación | Todos los PR se abren y mezclan desde la cuenta de Frank; la revisión de otra persona no queda registrada en GitHub (guía §15, verificaciones 16 y 17). Mitigación: comentario de autorrevisión con el responsable del módulo y validación humana en `docs/declaracion-ia.md`. | Gobierno | Etapa 0 | Abierto hasta invitar colaboradores |
| PEN-09 | Seguridad | `npm audit` reporta 25 vulnerabilidades heredadas del prototipo (2 críticas y 6 altas). Críticas: `tinypool` (solo desarrollo, vía vitest 3). Altas en producción: `react-router` 7.13.0 (corregida en 7.18.5), `@grpc/grpc-js` vía `firebase`. Altas en desarrollo: `vite` 6.3.5 (corregida en 6.4.6). El resto, moderadas, viene de `firebase-tools`. Python: sin vulnerabilidades conocidas. El CI bloquea solo críticas de producción hasta corregirlas. | Dependencias | Etapa 1 | Abierto |
| PEN-10 | Limitación | El CI acepta suites vacías y omite el build mientras no hay código: `--passWithNoTests` en Vitest y código 5 de pytest. Se retira en la etapa 2 (pytest) y en la 3 (Vitest y build). | CI | Etapa 1 | Cerrado en la etapa 3: Vitest y build también son obligatorios |
| PEN-11 | Limitación | El CI no tiene lint, formato, cobertura ni escaneo de secretos (guía §12). El prototipo no trae configuración de linter. | CI | Etapa 1 | Abierto |
| PEN-12 | Limitación | Las pruebas muestran `StarletteDeprecationWarning`: el `TestClient` de FastAPI pide `httpx2` en lugar de `httpx`. No falla hoy; puede romperse al actualizar Starlette. | Pruebas backend | Etapa 2 | Abierto |
| PEN-13 | Limitación | `scripts/create_superadmin.py` es interactivo (usa `getpass`); en la etapa 2 solo se verificó que carga y que la base se prepara, no el flujo completo por consola. | Scripts | Etapa 2 | Abierto |
| PEN-14 | Limitación | Mientras no existan `/api/products` (etapa 5) y `/api/sales` (etapa 6), el Dashboard de un negocio con inventario o POS muestra el aviso «No se pudieron cargar los indicadores. Not Found» y sus indicadores quedan en cero. Verificado en el navegador. | Dashboard | Etapa 3 | Abierto hasta las etapas 5 y 6 |
| PEN-15 | Limitación | El menú lateral (`Layout.tsx`) se porta completo: los enlaces de módulos aún no portados (POS, ventas, productos, bodega, restaurante, hotel, servicios, alertas; suscripción ya portada en la etapa 4) y la ruta `/platform` del SUPERADMIN muestran la página 404 hasta su etapa. | Frontend | Etapa 3 | Abierto; se cierra módulo a módulo |
| PEN-16 | Seguridad | `src/app/services/desktop.ts` (modo escritorio, aplazado) se porta sin cambios porque `dataService.ts`, `Layout.tsx` y `Login.tsx` dependen de él. Contiene cuentas demo con contraseñas en texto plano (dominio `.test`) que solo se usan si la app corre como escritorio (`VITE_DESKTOP` o el puente de Electron); en la web nunca se activan. El seed `public/desktop-seed.json` no se porta. Decidir si se retira el modo escritorio. | Frontend | Etapa 3 | Aplazado por decisión del equipo |
| PEN-17 | Limitación | `npm run build` advierte que el paquete JS supera 500 kB (sin división de código). No falla. | Frontend | Etapa 3 | Abierto |
| PEN-18 | Limitación | El asistente de configuración inicial (`BusinessSetup`) no pasó del paso 1 en el navegador integrado con el panel oculto (animación sin cuadros); se verificó con su prueba `BusinessSetup.test.tsx` y guardando la configuración por la API. Falta revisarlo a mano con el navegador visible. | Frontend | Etapa 3 | Abierto |
