# Operación

Runbooks y procedimientos: instalación, arranque, copias de seguridad,
creación del SUPERADMIN, datos de demostración y despliegue.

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

Crea `backups/manager_stock_<fecha>.db` (copia consistente de SQLite) y copia
las fotos subidas. La carpeta `backups/` no se versiona.
