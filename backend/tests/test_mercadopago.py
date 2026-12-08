"""Mercado Pago: webhook firmado, verificación contra la API, prueba gratis única, cambios de plan y funciones por plan.

La API de Mercado Pago se simula con httpx.MockTransport: ningún dato llega a internet.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-mercadopago-test-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.core import config, rate_limit  # noqa: E402
from backend.main import app, connection, hash_password  # noqa: E402
from backend.routers import subscriptions as subs_router  # noqa: E402
from backend.services import mercadopago as mp  # noqa: E402
from backend.services.subscriptions import add_month  # noqa: E402

PASSWORD = "PruebaSegura123!"
SECRET = "secreto-webhook-de-prueba"
TOKEN = "APP_USR-token-de-prueba"
PLAN_TRIAL = "2c9380847e0000000000000000000001"
PLAN_NO_TRIAL = "2c9380847e0000000000000000000002"
PLAN_BUSINESS = "2c9380847e0000000000000000000003"
PLAN_ENTERPRISE = "2c9380847e0000000000000000000004"
LINK = "https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id="


class FakeMercadoPago:
    """Estado de la API simulada: suscripciones, cobros y llamadas recibidas."""

    def __init__(self):
        self.preapprovals: dict[str, dict] = {}
        self.payments: dict[str, dict] = {}
        self.calls: list[tuple[str, str]] = []
        self.down = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.calls.append((request.method, request.url.path))
        assert request.headers["authorization"] == f"Bearer {TOKEN}", "the backend authenticates every call"
        assert request.url.host == "api.mercadopago.com"
        if self.down:
            return httpx.Response(503, json={"message": "unavailable"})
        path = request.url.path
        if path == "/authorized_payments/search":
            pre_id = request.url.params.get("preapproval_id")
            return httpx.Response(200, json={"results": [p for p in self.payments.values() if p["preapproval_id"] == pre_id]})
        if path.startswith("/preapproval/"):
            pre_id = path.rsplit("/", 1)[1]
            if pre_id not in self.preapprovals:
                return httpx.Response(404, json={"message": "not found"})
            if request.method == "PUT":
                self.preapprovals[pre_id]["status"] = json.loads(request.content)["status"]
            return httpx.Response(200, json=self.preapprovals[pre_id])
        if path.startswith("/authorized_payments/"):
            ap_id = path.rsplit("/", 1)[1]
            return httpx.Response(200, json=self.payments[ap_id]) if ap_id in self.payments else httpx.Response(404, json={})
        return httpx.Response(404, json={})

    def preapproval(self, pre_id: str, mp_plan: str, amount: float, *, payer: int, reference: str | None = None,
                    trial: bool = False, status: str = "authorized", currency: str = "COP") -> None:
        recurring = {"frequency": 1, "frequency_type": "months", "transaction_amount": amount, "currency_id": currency}
        if trial:
            recurring["free_trial"] = {"frequency": 1, "frequency_type": "months"}
        self.preapprovals[pre_id] = {"id": pre_id, "preapproval_plan_id": mp_plan, "status": status, "payer_id": payer,
                                     "external_reference": reference, "auto_recurring": recurring}

    def payment(self, ap_id: str, pre_id: str, amount: float, payment_id: int, status: str = "approved") -> None:
        self.payments[ap_id] = {"id": ap_id, "preapproval_id": pre_id, "transaction_amount": amount, "currency_id": "COP",
                                "status": "processed", "payment": {"id": payment_id, "status": status}}


def signature(data_id: str, request_id: str, secret: str = SECRET) -> str:
    ts = str(int(time.time() * 1000))
    signed_id = data_id.lower() if data_id.isalnum() else data_id  # como lo firma Mercado Pago
    manifest = f"id:{signed_id};request-id:{request_id};ts:{ts};"
    return f"ts={ts},v1={hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()}"


class World:
    def __init__(self, client: TestClient, fake: FakeMercadoPago):
        self.client = client
        self.fake = fake
        self.counter = 0
        with connection() as conn:
            conn.execute("INSERT INTO auth_users (id,business_id,full_name,email,password_hash,role) VALUES ('SA-MP',NULL,'Plataforma','sa@mp.local',?,'superadmin')", (hash_password(PASSWORD),))
        self.sa = {"Authorization": "Bearer " + client.post("/api/auth/login", json={"email": "sa@mp.local", "password": PASSWORD}).json()["access_token"]}

    def new_owner(self, email: str) -> tuple[dict, str]:
        rate_limit.reset_all()
        response = self.client.post("/api/auth/register", json={"name": "Dueña", "email": email, "password": PASSWORD})
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}, response.json()["user"]["businessId"]

    def checkout(self, owner: dict, plan_id: str) -> dict:
        response = self.client.put("/api/subscription", headers=owner, json={"planId": plan_id})
        assert response.status_code == 200, response.text
        return response.json()

    @staticmethod
    def reference(checkout: dict) -> str:
        return checkout["checkoutUrl"].split("external_reference=")[1]

    def webhook(self, topic: str, data_id: str, *, signed: bool = True, secret: str = SECRET) -> httpx.Response:
        subs_router.webhooks_by_ip.reset()
        self.counter += 1
        request_id = f"req-{self.counter}"
        headers = {"x-request-id": request_id}
        if signed:
            headers["x-signature"] = signature(data_id, request_id, secret)
        return self.client.post(f"/api/webhooks/mercadopago?data.id={data_id}&type={topic}", headers=headers,
                                json={"type": topic, "action": "updated", "data": {"id": data_id}})

    def current(self, owner: dict) -> dict:
        return self.client.get("/api/subscription", headers=owner).json()


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def close_to(actual: str, expected: datetime, seconds: int = 120) -> bool:
    return abs((parse(actual) - expected).total_seconds()) <= seconds


def check_webhook_security(world: World) -> None:
    world.fake.preapproval("preSEC", PLAN_TRIAL, 39900, payer=1, trial=True)
    assert world.webhook("subscription_preapproval", "preSEC", signed=False).status_code == 401
    assert world.webhook("subscription_preapproval", "preSEC", secret="otro-secreto").status_code == 401
    # Firma válida para otro id: no sirve para este recurso.
    subs_router.webhooks_by_ip.reset()
    forged = world.client.post("/api/webhooks/mercadopago?data.id=preSEC&type=subscription_preapproval",
                               headers={"x-request-id": "r", "x-signature": signature("otroId", "r")}, json={})
    assert forged.status_code == 401
    big = world.client.post("/api/webhooks/mercadopago?data.id=preSEC&type=subscription_preapproval",
                            headers={"x-request-id": "r2", "x-signature": signature("preSEC", "r2")}, content=b"{" + b" " * 20000 + b"}")
    assert big.status_code == 413
    original = config.MERCADOPAGO_WEBHOOK_SECRET
    config.MERCADOPAGO_WEBHOOK_SECRET = ""
    try:
        assert world.webhook("subscription_preapproval", "preSEC").status_code == 503, "without a secret the webhook fails closed"
    finally:
        config.MERCADOPAGO_WEBHOOK_SECRET = original
    # Un id con caracteres de ruta nunca llega a la API.
    calls_before = len(world.fake.calls)
    subs_router.webhooks_by_ip.reset()
    weird = world.client.post("/api/webhooks/mercadopago", params={"data.id": "../payments", "type": "subscription_preapproval"},
                              headers={"x-request-id": "r3", "x-signature": signature("../payments", "r3")}, json={})
    assert weird.status_code == 200 and weird.json()["result"] == "ignored"
    assert len(world.fake.calls) == calls_before


def check_trial_then_first_charge(world: World) -> tuple[dict, str]:
    owner, business = world.new_owner("prueba@mp.local")
    checkout = world.checkout(owner, "entrepreneur")
    assert checkout["checkoutWithTrial"] and PLAN_TRIAL in checkout["checkoutUrl"]
    assert checkout["plan"]["id"] == "none", "asking for a plan never unlocks it"
    world.fake.preapproval("preA1", PLAN_TRIAL, 39900, payer=111, reference=world.reference(checkout), trial=True)

    response = world.webhook("subscription_preapproval", "preA1")
    assert response.status_code == 200 and response.json()["result"] == "trial_started", response.text
    current = world.current(owner)
    assert current["plan"]["id"] == "entrepreneur" and current["onTrial"] and current["inForce"]
    assert close_to(current["expiresAt"], datetime.now(timezone.utc) + timedelta(days=30))
    assert current["trialAvailable"] is False
    trial_end = parse(current["expiresAt"])

    # El webhook repetido no da otra prueba ni cambia la fecha.
    assert world.webhook("subscription_preapproval", "preA1").status_code == 200
    assert world.current(owner)["expiresAt"] == current["expiresAt"]

    # Primer cobro al terminar la prueba: suma un mes desde el fin de la prueba.
    world.fake.payment("ap1", "preA1", 39900, 9001)
    paid = world.webhook("subscription_authorized_payment", "ap1")
    assert paid.json()["result"] == "payment_applied", paid.text
    after = world.current(owner)
    assert not after["onTrial"] and close_to(after["expiresAt"], add_month(trial_end))
    assert world.webhook("subscription_authorized_payment", "ap1").json()["result"] == "duplicate"
    assert world.current(owner)["expiresAt"] == after["expiresAt"], "the same charge never adds two periods"

    # Cobro rechazado: no activa nada.
    world.fake.payment("ap2", "preA1", 39900, 9002, status="rejected")
    assert world.webhook("subscription_authorized_payment", "ap2").json()["result"] == "payment_rejected"
    assert world.current(owner)["expiresAt"] == after["expiresAt"]
    return owner, business


def check_trial_once_per_payer_and_business(world: World) -> None:
    owner, _ = world.new_owner("repite@mp.local")
    checkout = world.checkout(owner, "entrepreneur")
    # La misma cuenta de Mercado Pago (payer 111) ya usó la prueba en otro negocio.
    world.fake.preapproval("preB1", PLAN_TRIAL, 39900, payer=111, reference=world.reference(checkout), trial=True)
    assert world.webhook("subscription_preapproval", "preB1").json()["result"] == "awaiting_payment"
    current = world.current(owner)
    assert current["plan"]["id"] == "none" and current["pendingPlan"]["id"] == "entrepreneur"
    # Un negocio que ya usó la prueba recibe el link sin prueba (si está configurado).
    with connection() as conn:
        conn.execute("INSERT INTO subscription_trials (business_id,payer_key,preapproval_id,plan_id,granted_at,ends_at) VALUES (?,?,?,?,?,?)",
                     (current["businessId"], None, "x", "entrepreneur", "2026-01-01T00:00:00+00:00", "2026-01-31T00:00:00+00:00"))
    again = world.checkout(owner, "entrepreneur")
    assert again["checkoutWithTrial"] is False and PLAN_NO_TRIAL in again["checkoutUrl"]


def check_amount_and_plan_validation(world: World) -> None:
    owner, _ = world.new_owner("monto@mp.local")
    checkout = world.checkout(owner, "business")
    ref = world.reference(checkout)
    world.fake.preapproval("preC1", PLAN_BUSINESS, 1600, payer=333, reference=ref)  # monto definido por el cliente
    assert world.webhook("subscription_preapproval", "preC1").json()["result"] == "rejected"
    world.fake.preapproval("preC2", "2c9380847e00000000000000000000ff", 79900, payer=333, reference=ref)  # plan ajeno
    assert world.webhook("subscription_preapproval", "preC2").json()["result"] == "rejected"
    world.fake.preapproval("preC3", PLAN_BUSINESS, 79900, payer=333, reference=ref, currency="USD")
    assert world.webhook("subscription_preapproval", "preC3").json()["result"] == "rejected"
    # Cobro por menos del precio del plan: no se aplica.
    world.fake.preapproval("preC4", PLAN_BUSINESS, 79900, payer=333, reference=ref)
    assert world.webhook("subscription_preapproval", "preC4").json()["result"] == "awaiting_payment"
    world.fake.payment("apC4", "preC4", 100, 9401)
    assert world.webhook("subscription_authorized_payment", "apC4").json()["result"] == "amount_mismatch"
    assert world.current(owner)["plan"]["id"] == "none"
    # Mercado Pago caído: 502 para que reintente; nada cambia.
    world.fake.down = True
    try:
        assert world.webhook("subscription_preapproval", "preC4").status_code == 502
    finally:
        world.fake.down = False


def check_owner_confirmation(world: World) -> None:
    owner, business = world.new_owner("retorno@mp.local")
    # Sin intento de pago no se puede reclamar una suscripción ajena.
    world.fake.preapproval("preD1", PLAN_BUSINESS, 79900, payer=444, reference=None)
    world.fake.payment("apD1", "preD1", 79900, 9501)
    blocked = world.client.post("/api/subscription/mercadopago/confirm", headers=owner, json={"preapprovalId": "preD1"})
    assert blocked.status_code == 409, blocked.text
    world.checkout(owner, "business")
    confirmed = world.client.post("/api/subscription/mercadopago/confirm", headers=owner, json={"preapprovalId": "preD1"})
    assert confirmed.status_code == 200 and confirmed.json()["mercadoPagoResult"] == "payment_applied", confirmed.text
    assert confirmed.json()["plan"]["id"] == "business"
    # Otro negocio con su propio intento no puede apropiarse de esa suscripción.
    thief, _ = world.new_owner("ajeno@mp.local")
    world.checkout(thief, "business")
    stolen = world.client.post("/api/subscription/mercadopago/confirm", headers=thief, json={"preapprovalId": "preD1"})
    assert stolen.status_code == 409 and world.current(thief)["plan"]["id"] == "none"
    # Una suscripción creada antes de pulsar «Pagar» no se puede reclamar.
    old_owner, _ = world.new_owner("antigua@mp.local")
    world.fake.preapproval("preD2", PLAN_BUSINESS, 79900, payer=446, reference=None)
    world.fake.preapprovals["preD2"]["date_created"] = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    world.checkout(old_owner, "business")
    late = world.client.post("/api/subscription/mercadopago/confirm", headers=old_owner, json={"preapprovalId": "preD2"})
    assert late.status_code == 409, late.text
    bad = world.client.post("/api/subscription/mercadopago/confirm", headers=owner, json={"preapprovalId": "../x"})
    assert bad.status_code == 422
    # Con la suscripción vinculada no se puede abrir otra del mismo plan (doble cobro).
    assert world.client.put("/api/subscription", headers=owner, json={"planId": "business"}).status_code == 409


def check_upgrade_cancels_previous(world: World, owner: dict, business: str) -> None:
    checkout = world.checkout(owner, "enterprise")
    assert checkout["plan"]["id"] == "entrepreneur", "the current plan stays while the upgrade is paid"
    world.fake.preapproval("preA2", PLAN_ENTERPRISE, 149900, payer=111, reference=world.reference(checkout))
    world.fake.payment("apA2", "preA2", 149900, 9601)
    assert world.webhook("subscription_preapproval", "preA2").json()["result"] == "payment_applied"
    current = world.current(owner)
    assert current["plan"]["id"] == "enterprise" and current["pendingPlan"] is None
    assert world.fake.preapprovals["preA1"]["status"] == "cancelled", "the old subscription is cancelled so it is not charged twice"
    assert ("PUT", "/preapproval/preA1") in world.fake.calls

    # Cancelar en Mercado Pago respeta el periodo pagado.
    world.fake.preapprovals["preA2"]["status"] = "cancelled"
    assert world.webhook("subscription_preapproval", "preA2").json()["result"] == "preapproval_cancelled"
    after = world.current(owner)
    assert after["plan"]["id"] == "enterprise" and after["expiresAt"] == current["expiresAt"] and not after["mercadoPagoLinked"]


def check_features_per_plan(world: World) -> None:
    owner, business = world.new_owner("funciones@mp.local")
    config_body = {"type": "warehouse", "name": "Bodega", "currency": "COP", "taxRate": 0.19, "features": {"inventory": True, "pos": True}}
    assert world.client.put("/api/business/config", headers=owner, json=config_body).status_code == 200

    def plan(plan_id: str) -> None:
        expires = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat(timespec="seconds")
        with connection() as conn:
            conn.execute("UPDATE business_subscriptions SET plan_id=?,status='active',expires_at=? WHERE business_id=?", (plan_id, expires, business))

    gated = {"/api/custom-roles": "business", "/api/inventory/purchase-orders": "business", "/api/inventory/replenishment": "business",
             "/api/inventory/transfers": "enterprise", "/api/inventory/counts": "enterprise", "/api/audit": "enterprise"}
    world.client.get("/api/subscription", headers=owner)  # crea el registro
    plan("entrepreneur")
    assert world.client.get("/api/products", headers=owner).status_code == 200
    assert world.client.get("/api/inventory/lots", headers=owner).status_code == 200, "lots are part of the core inventory"
    for path, needed in gated.items():
        response = world.client.get(path, headers=owner)
        assert response.status_code == 402 and response.json()["requiredPlan"] == needed, (path, response.text)
    plan("business")
    for path, needed in gated.items():
        assert (world.client.get(path, headers=owner).status_code == 402) == (needed == "enterprise"), path
    plan("enterprise")
    for path in gated:
        assert world.client.get(path, headers=owner).status_code != 402, path
    info = world.client.get("/api/subscription/features", headers=owner).json()
    assert info["planId"] == "enterprise" and "audit_log" in info["features"]

    # Vencido: vuelve a solo lectura.
    with connection() as conn:
        conn.execute("UPDATE business_subscriptions SET expires_at=? WHERE business_id=?", ((datetime.now(timezone.utc) - timedelta(days=5, minutes=1)).isoformat(), business))
    assert world.client.get("/api/products", headers=owner).status_code == 200
    blocked = world.client.post("/api/products", headers=owner, json={"name": "X", "sku": "X1", "category": "Otros", "price": 1, "cost": 0, "stock": 0, "minStock": 0})
    assert blocked.status_code == 402 and blocked.json()["code"] == "SUBSCRIPTION_REQUIRED"
    assert world.client.post("/api/support/messages", headers=owner, json={"message": "Necesito ayuda con el pago"}).status_code != 402


def check_superadmin_links_unassigned(world: World) -> None:
    owner, business = world.new_owner("manual@mp.local")
    world.fake.preapproval("preE1", PLAN_BUSINESS, 79900, payer=555, reference=None)
    world.fake.payment("apE1", "preE1", 79900, 9701)
    assert world.webhook("subscription_preapproval", "preE1").json()["result"] == "unlinked"
    unlinked = world.client.get("/api/platform/subscriptions/unlinked", headers=world.sa).json()
    assert any(item["preapprovalId"] == "preE1" for item in unlinked)
    assert world.client.get("/api/platform/subscriptions/unlinked", headers=owner).status_code == 403
    linked = world.client.patch(f"/api/platform/subscriptions/{business}", headers=world.sa, json={"action": "link_mercadopago", "preapprovalId": "preE1"})
    assert linked.status_code == 200 and linked.json()["plan"]["id"] == "business", linked.text
    # Renovación automática posterior por webhook.
    world.fake.payment("apE2", "preE1", 79900, 9702)
    before = world.current(owner)["expiresAt"]
    assert world.webhook("subscription_authorized_payment", "apE2").json()["result"] == "payment_applied"
    assert close_to(world.current(owner)["expiresAt"], add_month(parse(before)))


def check_no_secrets_leak(world: World) -> None:
    for path in ("/api/subscription/plans",):
        assert TOKEN not in world.client.get(path).text and SECRET not in world.client.get(path).text


def run() -> None:
    fake = FakeMercadoPago()
    mp._transport = httpx.MockTransport(fake.handler)
    config.MERCADOPAGO_ACCESS_TOKEN = TOKEN
    config.MERCADOPAGO_WEBHOOK_SECRET = SECRET
    config.SUBSCRIPTION_PAYMENT_LINKS.update({"entrepreneur": LINK + PLAN_TRIAL, "entrepreneur_no_trial": LINK + PLAN_NO_TRIAL,
                                              "business": LINK + PLAN_BUSINESS, "enterprise": LINK + PLAN_ENTERPRISE})
    with TestClient(app) as client:
        world = World(client, fake)
        check_webhook_security(world)
        owner, business = check_trial_then_first_charge(world)
        check_trial_once_per_payer_and_business(world)
        check_amount_and_plan_validation(world)
        check_owner_confirmation(world)
        check_upgrade_cancels_previous(world, owner, business)
        check_features_per_plan(world)
        check_superadmin_links_unassigned(world)
        check_no_secrets_leak(world)
    print("OK: firma del webhook, verificación en la API, prueba gratis única, montos y planes, confirmación del propietario, cambio de plan, funciones por plan y vinculación manual.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
