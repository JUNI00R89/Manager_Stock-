"""Hallazgos P1 #3 y P2 #4 del informe de seguridad (docs/security/informe-hallazgos-2026-11-15.md):

- #3: repetir la clave idempotente de una venta con otro contenido, o desde
  otro usuario, no es un reintento y responde 409 sin revelar la venta.
- #4: una venta de un turno de caja cerrado no se puede anular (se usa una
  devolución desde el turno actual); en un turno abierto sí.

Es la parte de ventas de test_revision_tecnica.py del prototipo, que además
prueba citas (etapa 10).
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-sales-review-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.core import rate_limit  # noqa: E402
from backend.core.db import connection  # noqa: E402
from backend.main import app  # noqa: E402
from backend.tests.plan_support import activate_all_plans  # noqa: E402

PASSWORD = "PruebaSegura123!"
CONFIG = {"type": "retail", "name": "Tienda Revisión", "currency": "COP", "taxRate": 0,
          "features": {"inventory": True, "pos": True}}


def login(client: TestClient, email: str) -> dict:
    token = client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def run() -> None:
    rate_limit.reset_all()
    with TestClient(app) as client:
        owner = {"Authorization": "Bearer " + client.post("/api/auth/register", json={"name": "Dueña", "email": "duena@ventas.local", "password": PASSWORD}).json()["access_token"]}
        activate_all_plans()
        assert client.put("/api/business/config", headers=owner, json=CONFIG).status_code == 200
        business_id = client.get("/api/auth/me", headers=owner).json()["businessId"]
        with connection() as conn:
            conn.execute("INSERT INTO business_subscriptions (business_id,plan_id,status) VALUES (?,'business','active') "
                         "ON CONFLICT(business_id) DO UPDATE SET plan_id=excluded.plan_id, status=excluded.status", (business_id,))

        role = client.post("/api/custom-roles", headers=owner, json={"name": "Vendedor", "permissions": ["sales.view", "sales.create", "cash.view", "cash.manage"]}).json()
        assert client.post("/api/users", headers=owner, json={"name": "Vendedor", "email": "vendedor@ventas.local", "password": PASSWORD, "customRoleId": role["id"]}).status_code == 201
        seller = login(client, "vendedor@ventas.local")
        seller_session = client.post("/api/cash/sessions", headers=seller, json={"openingAmount": 0}).json()["id"]

        assert client.post("/api/product-categories", headers=owner, json={"name": "Insumos"}).status_code in (201, 409)
        product = client.post("/api/products", headers=owner, json={"name": "Champú", "sku": "CH1", "category": "Insumos", "price": 22000, "cost": 9000, "stock": 50, "minStock": 1}).json()

        # 3. Clave repetida con otro contenido u otro usuario: no es un reintento.
        sale = {"idempotencyKey": "rev-venta-0001", "items": [{"productId": product["id"], "quantity": 1}], "paymentMethod": "card"}
        first = client.post("/api/sales", headers=owner, json=sale)
        assert first.status_code == 201, first.text
        retry = client.post("/api/sales", headers=owner, json=sale)
        assert retry.status_code in (200, 201) and retry.json()["id"] == first.json()["id"], "un reintento real devuelve la misma venta"
        changed = client.post("/api/sales", headers=owner, json={**sale, "items": [{"productId": product["id"], "quantity": 2}]})
        assert changed.status_code == 409, changed.text
        stolen = client.post("/api/sales", headers=seller, json={**sale, "cashSessionId": seller_session})
        assert stolen.status_code == 409 and first.json()["id"] not in stolen.text, stolen.text

        # 4. Una venta de un turno cerrado no se anula; en un turno abierto sí.
        till = client.post("/api/cash/sessions", headers=owner, json={"openingAmount": 0}).json()["id"]
        old_sale = client.post("/api/sales", headers=owner, json={"idempotencyKey": "rev-venta-turno", "items": [{"productId": product["id"], "quantity": 1}], "paymentMethod": "cash", "cashSessionId": till}).json()
        assert client.post(f"/api/cash/sessions/{till}/close", headers=owner, json={"closingAmount": 22000}).json()["status"] == "closed"
        late = client.post(f"/api/sales/{old_sale['id']}/cancel", headers=owner)
        assert late.status_code == 409 and "devoluci" in late.json()["detail"], late.text
        same_till = client.post("/api/cash/sessions", headers=owner, json={"openingAmount": 0}).json()["id"]
        fresh = client.post("/api/sales", headers=owner, json={"idempotencyKey": "rev-venta-turno-2", "items": [{"productId": product["id"], "quantity": 1}], "paymentMethod": "cash", "cashSessionId": same_till}).json()
        assert client.post(f"/api/sales/{fresh['id']}/cancel", headers=owner).status_code == 200, "un turno abierto sí puede anular"
    print("OK: la clave de una venta queda ligada a su contenido y a su usuario; no se anulan ventas de turnos cerrados.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
