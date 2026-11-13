"""Negocio suspendido y soporte del propietario sobre una base SQLite desechable.

Prueba básica agregada en la etapa 2 del repositorio oficial: en el prototipo
solo se probaba dentro de la integración completa (test_sales_api.py). La
suspensión la hace el SUPERADMIN desde la plataforma (etapa 11); aquí se
simula directamente en la base de datos.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-support-test-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from backend.core import rate_limit  # noqa: E402
from backend.main import app, connection  # noqa: E402

PASSWORD = "PruebaSegura123!"


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def run() -> None:
    rate_limit.reset_all()
    with TestClient(app) as client:
        registered = client.post("/api/auth/register", json={"name": "Dueño Soporte", "email": "soporte@test.local", "password": PASSWORD})
        assert registered.status_code == 201, registered.text
        owner = bearer(registered.json()["access_token"])
        business_id = registered.json()["user"]["businessId"]
        user_id = registered.json()["user"]["id"]

        # Negocio activo y sin caso de soporte.
        status = client.get("/api/suspension/status", headers=owner).json()
        assert status["active"] is True and status["case"] is None and status["messages"] == []
        assert client.get("/api/support/case", headers=owner).json() is None
        assert client.get("/api/support/messages", headers=owner).json() == []
        assert client.post("/api/support/messages", headers=owner, json={"message": "Hola"}).status_code == 404
        assert client.post("/api/support/messages", headers=owner, json={"message": "   "}).status_code == 422

        # Suspensión con caso abierto (lo haría el SUPERADMIN).
        with connection() as conn:
            conn.execute("UPDATE businesses SET active=0,suspension_reason='Pago pendiente',suspension_description='Revisión',suspended_at=CURRENT_TIMESTAMP WHERE id=?", (business_id,))
            conn.execute("INSERT INTO support_cases (id,business_id,reason,description,status,created_by) VALUES ('CASE-1',?,'Pago pendiente','Revisión','open',?)", (business_id, user_id))

        blocked = client.get("/api/dashboard", headers=owner)
        assert blocked.status_code == 403 and blocked.json()["code"] == "BUSINESS_SUSPENDED", blocked.text
        assert client.get("/api/auth/me", headers=owner).json()["businessActive"] is False

        status = client.get("/api/suspension/status", headers=owner).json()
        assert status["active"] is False and status["reason"] == "Pago pendiente" and status["case"]["id"] == "CASE-1"
        sent = client.post("/api/support/messages", headers=owner, json={"message": "  Ya realicé el pago.  "})
        assert sent.status_code == 201 and sent.json()["message"] == "Ya realicé el pago." and sent.json()["senderRole"] == "owner"
        assert [m["message"] for m in client.get("/api/support/messages", headers=owner).json()] == ["Ya realicé el pago."]

        # Un caso resuelto se reabre cuando el propietario vuelve a escribir.
        with connection() as conn:
            conn.execute("UPDATE support_cases SET status='resolved' WHERE id='CASE-1'")
        assert client.post("/api/support/messages", headers=owner, json={"message": "Sigo sin acceso."}).status_code == 201
        assert client.get("/api/support/case", headers=owner).json()["status"] == "open"
    print("OK: estado de suspensión, bloqueo de rutas con negocio suspendido, caso y mensajes de soporte del propietario, reapertura de casos resueltos.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
