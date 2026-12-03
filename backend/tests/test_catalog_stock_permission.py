"""Hallazgo P1 #1 del informe de seguridad (docs/security/informe-hallazgos-2026-11-15.md):
un rol con catalog.edit puede renombrar un producto, pero cambiar su existencia
exige inventory.adjust y no deja movimientos si se rechaza.

Es la parte de catálogo de test_revision_tecnica.py del prototipo, que además
prueba ventas y citas (etapas 6 y 10).
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-catalog-stock-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.core import rate_limit  # noqa: E402
from backend.core.db import connection  # noqa: E402
from backend.main import app  # noqa: E402
from backend.tests.plan_support import activate_all_plans  # noqa: E402

PASSWORD = "PruebaSegura123!"
CONFIG = {"type": "retail", "name": "Tienda Permisos", "currency": "COP", "taxRate": 0.19,
          "features": {"inventory": True, "pos": True}}


def login(client: TestClient, email: str) -> dict:
    token = client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def movements(product_id: str) -> int:
    with connection() as conn:
        return conn.execute("SELECT count(*) FROM inventory_movements WHERE product_id=?", (product_id,)).fetchone()[0]


def run() -> None:
    rate_limit.reset_all()
    with TestClient(app) as client:
        owner = {"Authorization": "Bearer " + client.post("/api/auth/register", json={"name": "Dueña", "email": "duena@catalogo.local", "password": PASSWORD}).json()["access_token"]}
        activate_all_plans()
        assert client.put("/api/business/config", headers=owner, json=CONFIG).status_code == 200
        business_id = client.get("/api/auth/me", headers=owner).json()["businessId"]
        with connection() as conn:
            conn.execute("INSERT INTO business_subscriptions (business_id,plan_id,status) VALUES (?,'business','active') "
                         "ON CONFLICT(business_id) DO UPDATE SET plan_id=excluded.plan_id, status=excluded.status", (business_id,))

        role = client.post("/api/custom-roles", headers=owner, json={"name": "Editor", "permissions": ["catalog.view", "catalog.edit"]}).json()
        created = client.post("/api/users", headers=owner, json={"name": "Editor", "email": "editor@catalogo.local", "password": PASSWORD, "customRoleId": role["id"]})
        assert created.status_code == 201, created.text
        editor = login(client, "editor@catalogo.local")

        assert client.post("/api/product-categories", headers=owner, json={"name": "Insumos"}).status_code in (201, 409)
        product = client.post("/api/products", headers=owner, json={"name": "Champú", "sku": "CH1", "category": "Insumos", "price": 20000, "cost": 9000, "stock": 10, "minStock": 1}).json()
        body = {"name": "Champú grande", "sku": "CH1", "category": "Insumos", "price": 22000, "cost": 9000, "stock": 10, "minStock": 1}

        assert client.put(f"/api/products/{product['id']}", headers=editor, json=body).status_code == 200, "renombrar es trabajo de catálogo"
        before = movements(product["id"])
        blocked = client.put(f"/api/products/{product['id']}", headers=editor, json={**body, "stock": 15})
        assert blocked.status_code == 403, blocked.text
        stock = {p["id"]: p["stock"] for p in client.get("/api/products", headers=owner).json()}[product["id"]]
        assert stock == 10 and movements(product["id"]) == before, "sin cambio de existencia ni movimiento"
        assert client.put(f"/api/products/{product['id']}", headers=owner, json={**body, "stock": 15}).status_code == 200, "el propietario sí puede ajustar"
        assert movements(product["id"]) == before + 1
    print("OK: catalog.edit renombra pero no cambia existencias; el ajuste exige inventory.adjust.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
