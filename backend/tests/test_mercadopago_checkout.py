"""Pasarela propia (Checkout Bricks): suscripción con tarjeta y pago del mes con PSE/Efecty.

La API de Mercado Pago se simula con httpx.MockTransport: ningún dato llega a internet.
"""
from __future__ import annotations

import hashlib
import hmac
import itertools
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-mp-checkout-test-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.core import config, rate_limit  # noqa: E402
from backend.main import app  # noqa: E402
from backend.routers import subscriptions as subs_router  # noqa: E402
from backend.services import mercadopago as mp  # noqa: E402
from backend.services.subscriptions import add_month  # noqa: E402

PASSWORD = "PruebaSegura123!"
SECRET = "secreto-webhook-de-prueba"
TOKEN = "TEST-token-de-prueba"
PUBLIC_KEY = "TEST-public-key-de-prueba"


class FakeMercadoPago:
    def __init__(self):
        self.preapprovals: dict[str, dict] = {}
        self.payments: dict[str, dict] = {}
        self.sent: list[tuple[str, str, dict, dict]] = []
        self.ids = itertools.count(1000)
        self.payer_for_token: dict[str, int] = {}
        self.next_payment_status = "approved"
        self.reject_cards = False

    def order(self, pay_id: str) -> dict:
        """Así devuelve Mercado Pago una order."""
        p = self.payments[pay_id]
        status = {"approved": "processed", "pending": "action_required", "rejected": "failed", "cancelled": "canceled"}.get(p["status"], p["status"])
        method = {"id": p["payment_method_id"], **({"redirect_url": "https://www.mercadopago.com.co/sandbox/payments/pse/redirect"} if p["status"] == "pending" else {})}
        return {"id": pay_id, "external_reference": p["external_reference"], "status": status, "status_detail": status, "total_amount": p["transaction_amount"], "currency": "COP",
                "transactions": {"payments": [{"status": status, "status_detail": "insufficient_amount" if status == "failed" else status, "payment_method": method}]}}

    def handler(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == f"Bearer {TOKEN}"
        assert request.url.host == "api.mercadopago.com"
        path, method = request.url.path, request.method
        body = json.loads(request.content) if request.content else {}
        self.sent.append((method, path, body, dict(request.headers)))
        if method == "POST" and path == "/preapproval":
            if self.reject_cards:
                return httpx.Response(400, json={"message": "invalid card", "cause": [{"code": "card_rejected"}]})
            pre_id = f"pre{next(self.ids)}"
            self.preapprovals[pre_id] = {**body, "id": pre_id, "status": "authorized",
                                         "payer_id": self.payer_for_token.get(body["card_token_id"], 1)}
            self.preapprovals[pre_id].pop("card_token_id")
            if body["auto_recurring"].get("start_date"):  # así responde Mercado Pago, aunque no sea una prueba
                self.preapprovals[pre_id]["auto_recurring"]["free_trial"] = {"frequency": 1, "frequency_type": "months"}
            return httpx.Response(201, json=self.preapprovals[pre_id])
        if path.startswith("/preapproval/"):
            pre_id = path.rsplit("/", 1)[1]
            if method == "PUT":
                self.preapprovals[pre_id]["status"] = body["status"]
            return httpx.Response(200, json=self.preapprovals[pre_id])
        if method == "POST" and path == "/v1/orders":
            assert request.headers.get("x-idempotency-key", "").startswith("CHK"), "every payment carries an idempotency key"
            assert body["total_amount"] == body["transactions"]["payments"][0]["amount"]
            pay_id = f"ORD{next(self.ids)}"
            self.payments[pay_id] = {"id": pay_id, "status": self.next_payment_status, "transaction_amount": body["total_amount"],
                                     "external_reference": body["external_reference"], "payment_method_id": body["transactions"]["payments"][0]["payment_method"]["id"]}
            rejected = self.next_payment_status == "rejected"
            return httpx.Response(402 if rejected else 201, json={"errors": [], "data": self.order(pay_id)} if rejected else self.order(pay_id))
        if path.startswith("/v1/orders/") and method == "GET":
            return httpx.Response(200, json=self.order(path.rsplit("/", 1)[1]))
        if path == "/v1/orders":
            ref = request.url.params["external_reference"]
            return httpx.Response(200, json={"data": [self.order(k) for k, p in self.payments.items() if k.startswith("ORD") and p["external_reference"] == ref]})
        if path.startswith("/v1/payments/"):
            pay_id = path.rsplit("/", 1)[1]
            return httpx.Response(200, json=self.payments[pay_id]) if pay_id in self.payments else httpx.Response(404, json={})
        if path == "/authorized_payments/search":
            return httpx.Response(200, json={"results": []})
        return httpx.Response(404, json={})


def signature(data_id: str, request_id: str) -> str:
    ts = str(int(time.time() * 1000))
    signed = data_id.lower() if data_id.isalnum() else data_id
    digest = hmac.new(SECRET.encode(), f"id:{signed};request-id:{request_id};ts:{ts};".encode(), hashlib.sha256).hexdigest()
    return f"ts={ts},v1={digest}"


class World:
    def __init__(self, client: TestClient, fake: FakeMercadoPago):
        self.client, self.fake, self.n = client, fake, 0

    def owner(self, email: str) -> dict:
        rate_limit.reset_all()
        subs_router.checkouts_by_business.reset()
        response = self.client.post("/api/auth/register", json={"name": "Dueña", "email": email, "password": PASSWORD})
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def card(self, owner: dict, plan: str, token: str, payer: int, **extra):
        self.fake.payer_for_token[token] = payer
        return self.client.post("/api/subscription/card", headers=owner,
                                json={"planId": plan, "cardTokenId": token, "payerEmail": "pagador@correo.co", **extra})

    def pay(self, owner: dict, plan: str, form: dict):
        return self.client.post("/api/subscription/payment", headers=owner, json={"planId": plan, "formData": form})

    def webhook(self, topic: str, data_id: str):
        subs_router.webhooks_by_ip.reset()
        self.n += 1
        rid = f"req-{self.n}"
        return self.client.post(f"/api/webhooks/mercadopago?data.id={data_id}&type={topic}",
                                headers={"x-request-id": rid, "x-signature": signature(data_id, rid)}, json={"data": {"id": data_id}})

    def current(self, owner: dict) -> dict:
        return self.client.get("/api/subscription", headers=owner).json()


PSE_FORM = {"payment_method_id": "pse", "payment_type": "bank_transfer", "financial_institution": "1507",
            "payer": {"email": "pagador@correo.co", "entity_type": "individual", "first_name": "Ana", "last_name": "Pérez",
                      "identification": {"type": "CC", "number": "1020304050"},
                      "address": {"zip_code": "110111", "street_name": "Calle 1", "street_number": "2", "neighborhood": "Centro",
                                  "city": "Bogotá", "federal_unit": "Cundinamarca"},
                      "phone": {"area_code": "57", "number": "3001234567"}}}


def close_to(actual: str, expected: datetime, seconds: int = 120) -> bool:
    return abs((datetime.fromisoformat(actual.replace("Z", "+00:00")) - expected).total_seconds()) <= seconds


def check_disabled_until_configured(world: World) -> None:
    owner = world.owner("config@co.local")
    original = config.PUBLIC_APP_URL
    config.PUBLIC_APP_URL = "http://inseguro.local"
    try:
        info = world.client.get("/api/subscription/checkout-config", headers=owner).json()
        assert info["enabled"] is False and info["publicKey"] is None, "without HTTPS the checkout stays off"
        assert world.card(owner, "entrepreneur", "tok00000001", 1).status_code == 503
    finally:
        config.PUBLIC_APP_URL = original
    info = world.client.get("/api/subscription/checkout-config", headers=owner).json()
    assert info["enabled"] and info["publicKey"] == PUBLIC_KEY and TOKEN not in json.dumps(info)
    assert world.client.get("/api/subscription/checkout-config").status_code == 401


def check_card_trial(world: World) -> dict:
    owner = world.owner("tarjeta@co.local")
    # El navegador intenta poner otro monto: se ignora, el backend usa el precio del plan.
    response = world.card(owner, "entrepreneur", "tok00000002", payer=77, transaction_amount=1)
    assert response.status_code == 200 and response.json()["mercadoPagoResult"] == "trial_started", response.text
    method, path, body, _ = world.fake.sent[-1] if world.fake.sent[-1][1] == "/preapproval" else next(x for x in reversed(world.fake.sent) if x[1] == "/preapproval")
    recurring = body["auto_recurring"]
    assert recurring["transaction_amount"] == 39900 and recurring["currency_id"] == "COP"
    start = datetime.fromisoformat(recurring["start_date"].replace("Z", "+00:00"))
    assert abs((start - datetime.now(timezone.utc) - timedelta(days=30)).total_seconds()) < 120, "first charge after the free month"
    assert body["external_reference"].startswith("CHK") and body["back_url"].startswith("https://")
    current = world.current(owner)
    assert current["plan"]["id"] == "entrepreneur" and current["onTrial"] and current["mercadoPagoLinked"]
    # Ya tiene renovación automática: no puede abrir otra del mismo plan.
    assert world.card(owner, "entrepreneur", "tok00000003", payer=77).status_code == 409
    return owner


def check_trial_reused_by_payer(world: World) -> None:
    owner = world.owner("otra-tarjeta@co.local")
    response = world.card(owner, "entrepreneur", "tok00000004", payer=77)
    assert response.status_code == 409 and response.json()["code"] == "TRIAL_ALREADY_USED", response.text
    cancelled = [p for p in world.fake.preapprovals.values() if p["status"] == "cancelled"]
    assert cancelled, "the subscription with a free month is cancelled at Mercado Pago"
    assert world.current(owner)["plan"]["id"] == "none"
    retry = world.card(owner, "entrepreneur", "tok00000005", payer=77, useTrial=False)
    assert retry.status_code == 200 and retry.json()["mercadoPagoResult"] == "awaiting_payment", retry.text
    body = next(x for x in reversed(world.fake.sent) if x[1] == "/preapproval")[2]
    assert "start_date" not in body["auto_recurring"], "without trial the first charge is immediate"


def check_card_rejected(world: World) -> None:
    owner = world.owner("rechazo@co.local")
    world.fake.reject_cards = True
    try:
        response = world.card(owner, "business", "tok00000006", payer=90)
        assert response.status_code == 422 and "card_rejected" not in response.text
    finally:
        world.fake.reject_cards = False
    assert world.current(owner)["plan"]["id"] == "none"


def check_pse_month(world: World) -> None:
    owner = world.owner("pse@co.local")
    world.fake.next_payment_status = "pending"
    form = {**PSE_FORM, "transaction_amount": 1600}
    response = world.pay(owner, "business", form)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["paymentStatus"] == "pending" and data["redirectUrl"].startswith("https://"), data
    assert data["plan"]["id"] == "none", "a pending PSE payment does not unlock the plan"
    method, path, body, headers = next(x for x in reversed(world.fake.sent) if x[1] == "/v1/orders" and x[0] == "POST")
    assert body["total_amount"] == "79900", "the amount always comes from the plan, never from the browser"
    assert body["transactions"]["payments"][0]["payment_method"]["financial_institution"] == "1507" and body["additional_info"]["payer.ip_address"]
    assert body["config"]["online"]["callback_url"].startswith("https://")
    pay_id = list(world.fake.payments)[-1]

    # El banco aprueba: llega el webhook "payment" y se verifica en la API.
    world.fake.payments[pay_id]["status"] = "approved"
    assert world.webhook("order", pay_id).json()["result"] == "payment_applied"
    current = world.current(owner)
    assert current["plan"]["id"] == "business" and not current["mercadoPagoLinked"]
    assert close_to(current["expiresAt"], add_month(datetime.now(timezone.utc)))
    assert world.webhook("order", pay_id).json()["result"] == "duplicate"
    assert world.current(owner)["expiresAt"] == current["expiresAt"]

    # Pagar el mes siguiente por adelantado suma desde el vencimiento.
    world.fake.next_payment_status = "approved"
    subs_router.checkouts_by_business.reset()
    again = world.pay(owner, "business", {**PSE_FORM, "payment_method_id": "efecty", "financial_institution": None})
    assert again.status_code == 200 and again.json()["mercadoPagoResult"] == "payment_applied", again.text
    assert close_to(world.current(owner)["expiresAt"], add_month(datetime.fromisoformat(current["expiresAt"].replace("Z", "+00:00")), datetime.now(timezone.utc).day))


def check_payment_validation(world: World) -> None:
    owner = world.owner("validacion@co.local")
    for bad in ({**PSE_FORM, "payment_method_id": "../pse"}, {**PSE_FORM, "payment_type": "x"},
                {**PSE_FORM, "payer": {**PSE_FORM["payer"], "email": "no-es-correo"}}):
        assert world.pay(owner, "business", bad).status_code == 422
    world.fake.next_payment_status = "rejected"
    try:
        assert world.pay(owner, "enterprise", {**PSE_FORM, "payment_method_id": "visa", "token": "tok00000007"}).status_code == 422
    finally:
        world.fake.next_payment_status = "approved"
    assert world.current(owner)["plan"]["id"] == "none"
    # Un pago de otro comercio (sin intento nuestro) llega por webhook y no activa nada.
    world.fake.payments["555"] = {"id": 555, "status": "approved", "transaction_amount": 149900, "currency_id": "COP", "external_reference": "pedido-123"}
    assert world.webhook("payment", "555").json()["result"] == "unlinked_payment"
    # Monto menor al plan (p. ej. manipulado en Mercado Pago): no se aplica.
    with __import__("backend.main", fromlist=["connection"]).connection() as conn:
        conn.execute("INSERT INTO subscription_checkout_intents (id,business_id,plan_id,with_trial,created_at,expires_at) SELECT 'CHKfake1',business_id,'enterprise',0,'2026-01-01','2099-01-01' FROM auth_users WHERE email='validacion@co.local'")
    world.fake.payments["ORD556"] = {"id": "ORD556", "payment_method_id": "pse", "status": "approved", "transaction_amount": 1600, "currency_id": "COP", "external_reference": "CHKfake1"}
    assert world.webhook("order", "ORD556").json()["result"] == "amount_mismatch"
    assert world.current(owner)["plan"]["id"] == "none"
    # Solo el propietario paga.
    assert world.client.post("/api/subscription/payment", json={"planId": "business", "formData": PSE_FORM}).status_code == 401


def check_switch_from_card_to_other_plan(world: World, owner: dict) -> None:
    pre_id = next(p for p in world.fake.preapprovals.values() if p["auto_recurring"].get("start_date") and p["status"] == "authorized")["id"]
    subs_router.checkouts_by_business.reset()
    world.fake.next_payment_status = "approved"
    response = world.pay(owner, "enterprise", {**PSE_FORM, "payment_method_id": "visa", "token": "tok00000008"})
    assert response.status_code == 200 and response.json()["plan"]["id"] == "enterprise", response.text
    assert world.fake.preapprovals[pre_id]["status"] == "cancelled", "the old automatic card charge is cancelled"


def run() -> None:
    fake = FakeMercadoPago()
    mp._transport = httpx.MockTransport(fake.handler)
    config.MERCADOPAGO_ACCESS_TOKEN = TOKEN
    config.MERCADOPAGO_WEBHOOK_SECRET = SECRET
    config.MERCADOPAGO_PUBLIC_KEY = PUBLIC_KEY
    config.PUBLIC_APP_URL = "https://app.managerstock.test"
    with TestClient(app) as client:
        world = World(client, fake)
        check_disabled_until_configured(world)
        trial_owner = check_card_trial(world)
        check_trial_reused_by_payer(world)
        check_card_rejected(world)
        check_pse_month(world)
        check_payment_validation(world)
        check_switch_from_card_to_other_plan(world, trial_owner)
    print("OK: pasarela propia — tarjeta con prueba, prueba única por pagador, tarjeta rechazada, PSE/Efecty por mes, validación y cambio de plan.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
