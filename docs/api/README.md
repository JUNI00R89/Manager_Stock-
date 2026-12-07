# API

[`openapi.json`](openapi.json) es el contrato OpenAPI 3 de la API FastAPI
(139 rutas bajo `/api`). Se genera desde las rutas y los modelos de `backend/`,
así que coincide con la implementación:

```
python scripts/export_openapi.py          # escribe docs/api/openapi.json
python scripts/export_openapi.py --check  # falla si quedó desactualizado
```

La CI corre `--check` en el trabajo del backend: quien cambie una ruta o un
modelo debe regenerar el archivo en el mismo PR.

Con el backend encendido, el mismo contrato se puede explorar en
`http://127.0.0.1:8000/docs` (Swagger) y `http://127.0.0.1:8000/redoc`.

## Autenticación

Casi todas las rutas piden `Authorization: Bearer <token>`, que entregan
`POST /api/auth/login` y `POST /api/auth/register`. Las operaciones que se
pueden reenviar sin conexión aceptan el encabezado `Idempotency-Key`
(migración 017): si la operación ya llegó, se responde lo mismo sin repetirla.

## Códigos de error

| Código | Cuándo |
|---|---|
| 400 / 422 | Datos inválidos (validación de FastAPI o reglas del negocio) |
| 401 | Sin sesión o sesión vencida |
| 402 | El negocio no tiene un plan vigente o la función no está en su plan; queda en solo lectura |
| 403 | El usuario no tiene el permiso, o el negocio está suspendido |
| 404 | El recurso no existe en el negocio del usuario |
| 409 | Conflicto con el estado actual (por ejemplo, existencias que cambiaron o una reserva que se cruza) |
| 413 | Archivo demasiado grande (fotos de producto) |
| 429 | Demasiados intentos de inicio de sesión o registro |
