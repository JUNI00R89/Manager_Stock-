# Pendientes, defectos conocidos y limitaciones

Registro de lo que se conoce del prototipo y no se corrige al portarlo
(regla: se porta tal cual; las correcciones se deciden aparte y entran por
`fix/`). Cada etapa agrega o cierra filas.

| ID | Tipo | Descripción | Módulo | Detectado en | Estado |
|---|---|---|---|---|---|
| PEN-01 | Limitación | `backend/requirements*.txt` usa rangos de versión; no hay lockfile de Python como pide la guía (§3). | Configuración | Etapa 0 | Abierto |
| PEN-02 | Defecto | No existe edición (PUT) para habitaciones, servicios, profesionales y proveedores. | Hotel, servicios, inventario | Auditoría del prototipo | Abierto |
| PEN-03 | Defecto | Formatos mixtos de `created_at` en ventas. | Ventas | Auditoría del prototipo | Abierto |
| PEN-04 | Limitación | El esquema se crea desde código (`schema.sql` + migraciones en `backend/core/schema.py`), no con migraciones numeradas. | Base de datos | Etapa 0 | Abierto (ADR en etapa 2) |
| PEN-05 | Limitación | Módulos sin prueba propia en el prototipo: conteos, traslados y reportes de inventario, mesas; recetas, plataforma, soporte y dashboard solo se prueban en la integración final. | Varios | Análisis previo | Abierto |
| PEN-06 | Limitación | Las pruebas de Firebase (reglas y funciones) requieren emuladores y Java; las de navegador del hotel requieren Playwright y la app en marcha. No corren en el CI por defecto. | Restaurante, hotel | Análisis previo | Abierto |
| PEN-07 | Limitación | La app de escritorio (Electron) queda aplazada y fuera de este repositorio. | Escritorio | Etapa 0 | Aplazado |
| PEN-08 | Limitación | Todos los PR se abren y mezclan desde la cuenta de Frank; la revisión de otra persona no queda registrada en GitHub (guía §15, verificaciones 16 y 17). Mitigación: comentario de autorrevisión con el responsable del módulo y validación humana en `docs/declaracion-ia.md`. | Gobierno | Etapa 0 | Abierto hasta invitar colaboradores |
