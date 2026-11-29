"""El primer SUPERADMIN se puede crear desde variables de entorno, una sola vez."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-bootstrap-test-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.core.bootstrap import bootstrap_superadmin  # noqa: E402
from backend.main import app, connection  # noqa: E402


def count() -> int:
    with connection() as conn:
        return conn.execute("SELECT count(*) FROM auth_users WHERE role='superadmin'").fetchone()[0]


def run() -> None:
    os.environ.pop("MANAGER_STOCK_SUPERADMIN_EMAIL", None)
    with TestClient(app) as client:
        assert count() == 0, "nothing is created without the variables"
        os.environ["MANAGER_STOCK_SUPERADMIN_EMAIL"] = "Admin@Prueba.co"
        os.environ["MANAGER_STOCK_SUPERADMIN_PASSWORD"] = "corta"
        assert bootstrap_superadmin() is False and count() == 0, "weak passwords are refused"
        os.environ["MANAGER_STOCK_SUPERADMIN_PASSWORD"] = "ClaveDePrueba-2026!"
        assert bootstrap_superadmin() is True and count() == 1
        login = client.post("/api/auth/login", json={"email": "admin@prueba.co", "password": "ClaveDePrueba-2026!"})
        assert login.status_code == 200 and login.json()["user"]["role"] == "superadmin", login.text
        os.environ["MANAGER_STOCK_SUPERADMIN_EMAIL"] = "otro@prueba.co"
        assert bootstrap_superadmin() is False and count() == 1, "never a second one, never a password change"
    for key in ("MANAGER_STOCK_SUPERADMIN_EMAIL", "MANAGER_STOCK_SUPERADMIN_PASSWORD"):
        os.environ.pop(key, None)
    print("OK: SUPERADMIN inicial desde variables, una sola vez y con contraseña fuerte.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
