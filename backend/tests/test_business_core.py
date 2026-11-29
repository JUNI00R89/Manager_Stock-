"""Núcleo del negocio: configuración, dashboard, bitácora, usuarios, roles
personalizados, permisos por rol base y cambio de tipo de negocio, sobre una
base SQLite desechable.

Prueba básica agregada en la etapa 2 del repositorio oficial: en el prototipo
estos endpoints solo se probaban junto con productos y ventas.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-business-test-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from backend.core import rate_limit  # noqa: E402
from backend.main import app, connection  # noqa: E402
from backend.tests.plan_support import activate_all_plans  # noqa: E402

PASSWORD = "PruebaSegura123!"
RETAIL_CONFIG = {
    "type": "retail", "name": "Tienda de Prueba", "currency": "COP", "taxRate": 0.19,
    "features": {"inventory": True, "pos": True},
}


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def login(client: TestClient, email: str) -> str:
    response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def check_business_config(client: TestClient, owner: dict) -> None:
    assert client.get("/api/business/config", headers=owner).json() is None, "a new business starts unconfigured"
    assert client.put("/api/business/config", headers=owner, json={**RETAIL_CONFIG, "currency": "USD"}).status_code == 422
    saved = client.put("/api/business/config", headers=owner, json=RETAIL_CONFIG)
    assert saved.status_code == 200, saved.text
    assert client.get("/api/business/config", headers=owner).json()["name"] == "Tienda de Prueba"

    dashboard = client.get("/api/dashboard", headers=owner).json()
    assert dashboard["posEnabled"] and dashboard["inventoryEnabled"]
    assert dashboard["salesToday"] == 0 and dashboard["activeProducts"] == 0

    audit = client.get("/api/audit", headers=owner).json()
    assert any(row["entityType"] == "business_config" and row["action"] == "update" for row in audit)


def check_no_plan_is_read_only(client: TestClient, owner: dict) -> None:
    """Sin plan gratis: un negocio nuevo puede configurarse y consultar, pero no operar."""
    assert client.get("/api/subscription", headers=owner).json()["plan"]["id"] == "none"
    assert client.get("/api/business/config", headers=owner).status_code == 200
    blocked = client.post("/api/products", headers=owner, json={"name": "X", "sku": "X1", "category": "Otros", "price": 1, "cost": 0, "stock": 0, "minStock": 0})
    assert blocked.status_code == 402 and blocked.json()["code"] == "SUBSCRIPTION_REQUIRED", blocked.text
    staff = client.post("/api/users", headers=owner, json={"name": "Caja", "email": "caja-np@test.local", "password": PASSWORD, "role": "cashier"})
    assert staff.status_code == 402, staff.text


def check_plan_user_limit(client: TestClient, owner: dict) -> None:
    # Emprendedor: 3 usuarios en total (propietario + 2).
    with connection() as conn:
        conn.execute("UPDATE business_subscriptions SET plan_id='entrepreneur'")
    for i in (1, 2):
        made = client.post("/api/users", headers=owner, json={"name": f"Cajera {i}", "email": f"cajera{i}@test.local", "password": PASSWORD, "role": "cashier"})
        assert made.status_code == 201, made.text
    blocked = client.post("/api/users", headers=owner, json={"name": "Cajera Uno", "email": "cajera@test.local", "password": PASSWORD, "role": "cashier"})
    assert blocked.status_code == 409 and "plan" in blocked.json()["detail"].lower(), blocked.text
    # Roles personalizados y bitácora: solo desde planes superiores (402, no 403).
    locked = client.get("/api/custom-roles", headers=owner)
    assert locked.status_code == 402 and locked.json()["requiredPlan"] == "business", locked.text
    assert client.get("/api/audit", headers=owner).json()["requiredPlan"] == "enterprise"
    with connection() as conn:
        conn.execute("UPDATE business_subscriptions SET plan_id='enterprise'")


def check_roles_and_users(client: TestClient, owner: dict) -> None:
    invalid = client.post("/api/custom-roles", headers=owner, json={"name": "Raro", "permissions": ["platform.admin"]})
    assert invalid.status_code == 422

    role = client.post("/api/custom-roles", headers=owner, json={"name": "Catálogo", "permissions": ["catalog.create"]})
    assert role.status_code == 201, role.text
    role = role.json()
    assert role["permissions"][0] == "dashboard.view" and "catalog.view" in role["permissions"], "dependencies are expanded"
    assert client.post("/api/custom-roles", headers=owner, json={"name": "Catálogo", "permissions": []}).status_code == 409

    cashier = client.post("/api/users", headers=owner, json={"name": "Cajera Uno", "email": "cajera@test.local", "password": PASSWORD, "role": "cashier"})
    assert cashier.status_code == 201, cashier.text
    custom = client.post("/api/users", headers=owner, json={"name": "Auxiliar", "email": "auxiliar@test.local", "password": PASSWORD, "customRoleId": role["id"]})
    assert custom.status_code == 201, custom.text
    assert custom.json()["role"] == "cashier" and custom.json()["customRoleName"] == "Catálogo"
    assert {user["email"] for user in client.get("/api/users", headers=owner).json()} >= {"cajera@test.local", "auxiliar@test.local"}
    assert client.delete(f"/api/custom-roles/{role['id']}", headers=owner).status_code == 409, "a role in use cannot be deleted"

    cashier_auth = bearer(login(client, "cajera@test.local"))
    assert client.get("/api/business/config", headers=cashier_auth).status_code == 200
    assert client.get("/api/dashboard", headers=cashier_auth).status_code == 200
    assert client.put("/api/business/config", headers=cashier_auth, json=RETAIL_CONFIG).status_code == 403
    assert client.get("/api/audit", headers=cashier_auth).status_code == 403
    assert client.post("/api/custom-roles", headers=cashier_auth, json={"name": "X", "permissions": []}).status_code == 403

    custom_auth = bearer(login(client, "auxiliar@test.local"))
    assert client.get("/api/audit", headers=custom_auth).status_code == 403, "activity.view was not granted"

    # Desactivar a un empleado cierra sus sesiones abiertas.
    deactivated = client.patch(f"/api/users/{cashier.json()['id']}", headers=owner, json={"active": False})
    assert deactivated.status_code == 200 and deactivated.json()["active"] is False
    assert client.get("/api/auth/me", headers=cashier_auth).status_code == 401
    assert client.post("/api/auth/login", json={"email": "cajera@test.local", "password": PASSWORD}).status_code == 401


def check_type_transition(client: TestClient, owner: dict) -> None:
    hotel = {**RETAIL_CONFIG, "type": "hotel", "name": "Hotel de Prueba", "features": {"rooms": True}}
    assert client.put("/api/business/config", headers=owner, json=hotel).status_code == 200
    transitions = client.get("/api/business/type-transitions", headers=owner).json()
    assert len(transitions) == 1 and transitions[0]["oldType"] == "retail" and transitions[0]["newType"] == "hotel"
    restored = client.post(f"/api/business/type-transitions/{transitions[0]['id']}/restore", headers=owner)
    assert restored.status_code == 200, restored.text
    assert client.get("/api/business/config", headers=owner).json()["type"] == "retail"
    assert client.get("/api/business/type-transitions", headers=owner).json() == []


def check_logout(client: TestClient, owner: dict) -> None:
    assert client.post("/api/auth/logout", headers=owner).json() == {"ok": True}
    assert client.get("/api/auth/me", headers=owner).status_code == 401


def run() -> None:
    rate_limit.reset_all()
    with TestClient(app) as client:
        registered = client.post("/api/auth/register", json={"name": "Dueña Tienda", "email": "duena@test.local", "password": PASSWORD})
        assert registered.status_code == 201, registered.text
        owner = bearer(registered.json()["access_token"])
        check_no_plan_is_read_only(client, owner)
        activate_all_plans("enterprise")
        check_business_config(client, owner)
        check_plan_user_limit(client, owner)
        check_roles_and_users(client, owner)
        check_type_transition(client, owner)
        check_logout(client, owner)
    print("OK: configuración del negocio, dashboard, bitácora, límite de usuarios del plan, roles personalizados, permisos de cajero y rol personalizado, desactivación de empleados, cambio y restauración de tipo de negocio, cierre de sesión.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
