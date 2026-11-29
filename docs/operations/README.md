# Operación

Runbooks y procedimientos: instalación, arranque, copias de seguridad,
creación del SUPERADMIN, datos de demostración y despliegue.

- Probar gratis en internet con pagos de prueba: [prueba-gratis.md](prueba-gratis.md)
- Publicar en internet: [despliegue.md](despliegue.md)
- Suscripciones y pagos con Mercado Pago: [suscripciones-mercadopago.md](suscripciones-mercadopago.md)

## Backend en desarrollo (Windows)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Al arrancar, la API crea o migra la base (`MANAGER_STOCK_DB`). Salud:
`GET http://127.0.0.1:8000/api/health`.

## Crear el SUPERADMIN

La cuenta de plataforma no se crea desde el registro público:

```powershell
.venv\Scripts\python.exe scripts\create_superadmin.py
```

## Copia de seguridad

```powershell
.venv\Scripts\python.exe scripts\backup_database.py
```

Crea en `backend/data/backups/` (junto a la base; configurable con
`MANAGER_STOCK_BACKUP_DIR` o `--directory`) una copia consistente y verificada
`manager_stock_<fecha>_<id>.db`, su manifiesto `.json` con el hash SHA-256 y una
copia de las fotos subidas. Nada de esto se versiona.

Además, la API hace sola:

- una copia **automática diaria** (conserva las 14 más recientes; las manuales
  nunca se borran). Se desactiva con `MANAGER_STOCK_AUTO_BACKUP=0`;
- una copia **antes de aplicar migraciones** pendientes (ADR-004).

## Restaurar una copia

```powershell
.venv\Scripts\python.exe scripts\restore_database.py <copia.db> <ruta-nueva.db>
```

Restaura siempre en una ruta nueva (nunca sobre la base en uso) y verifica el
hash del manifiesto. Después se apunta `MANAGER_STOCK_DB` a la ruta nueva.
