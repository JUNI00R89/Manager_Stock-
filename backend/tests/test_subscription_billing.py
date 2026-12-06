"""Pasarela completa: avisos en cualquier orden, doble pago, gracia, cancelación, reembolsos, cambio de tarjeta,
respuestas perdidas, conciliación y correos. Mercado Pago se simula: nada llega a internet."""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from backend.tests import test_mercadopago_checkout as base  # noqa: E402  (fija la base temporal)
from backend.core import config  # noqa: E402
from backend.core.plans import effective_plan_id, parse_utc  # noqa: E402
from backend.main import app, connection, hash_password  # noqa: E402
from backend.routers import subscriptions as router  # noqa: E402
from backend.services import billing_emails, subscription_billing as billing  # noqa: E402
from backend.services.subscriptions import add_month  # noqa: E402

mp = base.mp
NOW = lambda: datetime.now(timezone.utc)  # noqa: E731


class Fake(base.FakeMercadoPago):
    """Agrega cobros recurrentes, búsquedas, reembolsos, contracargos y fallos de red."""

    def __init__(self):
        super().__init__()
        self.charges: dict[str, dict] = {}
        self.chargebacks: dict[str, list] = {}
        self.lose_response = self.fail_cancel = self.only_canceled = self.refund_async = self.refund_fails = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        path, method = request.url.path, request.method
        if path in ("/preapproval/search", "/v1/payments/search"):
            source = self.preapprovals if path.startswith("/preapproval") else self.payments
            ref = request.url.params["external_reference"]
            # La búsqueda de suscripciones real ignora external_reference y las devuelve todas.
            found = [x for x in source.values() if source is self.preapprovals or x.get("external_reference") == ref]
            return httpx.Response(200, json={"results": found[::-1][:50]})
        if path == "/authorized_payments/search":
            pre = request.url.params["preapproval_id"]
            limit, offset = int(request.url.params["limit"]), int(request.url.params["offset"])
            if limit > 12:
                return httpx.Response(400, json={"message": "Invalid value for limit"})
            mine = [c for c in self.charges.values() if c["preapproval_id"] == pre]
            return httpx.Response(200, json={"results": mine[offset:offset + limit], "paging": {"total": len(mine)}})
        if path.startswith("/authorized_payments/"):
            return httpx.Response(200, json=self.charges[path.rsplit("/", 1)[1]])
        if path.startswith("/v1/chargebacks/"):
            return httpx.Response(200, json={"payments": self.chargebacks[path.rsplit("/", 1)[1]]})
        if path.endswith(("/refunds", "/refund")):
            self.sent.append((method, path, {}, dict(request.headers)))
            if self.refund_fails:
                return httpx.Response(400, json={"message": "insufficient funds"})
            if not self.refund_async:
                self.payments[path.split("/")[3]].update(status="refunded", transaction_amount_refunded=1)
            return httpx.Response(201, json={"id": 1})
        if method == "PUT" and path.startswith("/preapproval/"):
            if self.fail_cancel:
                return httpx.Response(500, json={})
            if b"card_token_id" in request.content:
                self.sent.append((method, path, json.loads(request.content), dict(request.headers)))
                return httpx.Response(200, json=self.preapprovals[path.rsplit("/", 1)[1]])
            if self.only_canceled and b'"cancelled"' in request.content:
                return httpx.Response(400, json={"message": "invalid status"})
        if path.endswith("/cancel"):
            payment = self.payments[path.split("/")[3]]
            if payment["status"] != "pending":
                return httpx.Response(409, json={"errors": [{"code": "conflict"}]})
            payment["status"] = "cancelled"
            return httpx.Response(200, json=self.order(payment["id"]))
        response = super().handler(request)
        if method == "POST" and self.lose_response:
            raise httpx.ReadTimeout("sin respuesta", request=request)
        return response

    def charge(self, pre: dict, status: str = "approved", when: datetime | None = None, reference: bool = True) -> tuple[str, str]:
        """Cobro mensual: existe como authorized_payment y como payment."""
        n = next(self.ids)
        amount, date = pre["auto_recurring"]["transaction_amount"], (when or NOW()).isoformat()
        self.payments[str(n)] = {"id": n, "status": status, "transaction_amount": amount, "currency_id": "COP", "date_created": date,
                                 "payment_method_id": "visa", "external_reference": pre["external_reference"] if reference else None}
        self.charges[f"9{n}"] = {"id": int(f"9{n}"), "preapproval_id": pre["id"], "transaction_amount": amount, "currency_id": "COP",
                                 "date_created": date, "payment": {"id": n, "status": status}}
        return str(n), f"9{n}"


class World(base.World):
    def owner(self, email: str) -> dict:
        headers = super().owner(email)
        for limiter in (router.changes_by_business, router.refreshes_by_business):
            limiter.reset()
        return headers

    def post(self, owner: dict, path: str, body: dict | None = None, method: str = "POST"):
        router.checkouts_by_business.reset()
        router.changes_by_business.reset()
        return self.client.request(method, f"/api/subscription/{path}", headers=owner, json=body or {})

    def subscribe(self, owner: dict, plan: str = "business", payer: int = 1, **extra) -> dict:
        router.checkouts_by_business.reset()
        response = self.card(owner, plan, f"tok{next(self.fake.ids):08d}", payer, **extra)
        assert response.status_code == 200, response.text
        return list(self.fake.preapprovals.values())[-1]

    def active(self, owner: dict, plan: str = "business") -> tuple[dict, str]:
        pre = self.subscribe(owner, plan)
        payment, charge = self.fake.charge(pre)
        assert self.webhook("subscription_authorized_payment", charge).json()["result"] == "payment_applied"
        return pre, payment

    def set(self, owner: dict, **columns) -> None:
        business = self.current(owner)["businessId"]
        with connection() as conn:
            conn.execute(f"UPDATE business_subscriptions SET {','.join(f'{c}=?' for c in columns)} WHERE business_id=?", (*columns.values(), business))

    def history(self, owner: dict) -> list[dict]:
        return self.client.get("/api/subscription/payments", headers=owner).json()


def day(value: str) -> datetime:
    return parse_utc(value)


def check_calendar() -> None:
    jan31 = datetime(2027, 1, 31, 12, tzinfo=timezone.utc)
    feb = add_month(jan31, 31)
    assert (feb.month, feb.day) == (2, 28) and add_month(feb, 31).day == 31, "el día de cobro no se corre"
    assert add_month(datetime(2026, 12, 5, tzinfo=timezone.utc)) == datetime(2027, 1, 5, tzinfo=timezone.utc)
    end = "2027-02-05T12:00:00+00:00"
    at = lambda d, h=13: datetime(2027, 2, d, h, tzinfo=timezone.utc)  # noqa: E731
    assert effective_plan_id("business", "active", end, at(10, 11)) == "business", "cinco días de gracia"
    assert effective_plan_id("business", "active", end, at(10)) == "none"
    assert effective_plan_id("business", "active", end, at(5), cancelled_at=end) == "none", "sin gracia si canceló"


def check_any_webhook_order(w: World) -> None:
    for i, order in enumerate((("subscription_authorized_payment", "payment"), ("payment", "subscription_authorized_payment"))):
        owner = w.owner(f"orden{i}@b.local")
        pre = w.subscribe(owner)
        payment, charge = w.fake.charge(pre)
        for topic in order:
            assert w.webhook(topic, payment if topic == "payment" else charge).status_code == 200
        current = w.current(owner)
        assert current["mercadoPagoLinked"] and current["plan"]["id"] == "business"
        assert base.close_to(current["expiresAt"], add_month(NOW())), "un solo mes"
        upgraded = w.pay(owner, "enterprise", {**base.PSE_FORM})
        assert upgraded.status_code == 200 and upgraded.json()["plan"]["id"] == "enterprise", upgraded.text
        assert w.fake.preapprovals[pre["id"]]["status"] == "cancelled", "la suscripción anterior no sigue cobrando"
        # Repetir avisos viejos no revive la suscripción anterior.
        w.webhook("subscription_authorized_payment", charge)
        assert not w.current(owner)["mercadoPagoLinked"] and w.current(owner)["plan"]["id"] == "enterprise"


def check_no_double_subscription(w: World) -> None:
    owner = w.owner("doble@b.local")
    first = w.subscribe(owner)
    again = w.card(owner, "business", "tokDOBLE001", 1)
    assert again.status_code == 409 and "confirmando" in again.json()["detail"], again.text
    assert w.pay(owner, "business", {**base.PSE_FORM}).status_code == 409, "tampoco por otro medio"
    # Primer cobro rechazado: se cancela esa suscripción y se puede intentar con otra tarjeta.
    w.fake.charge(first, "rejected")
    second = w.subscribe(owner)
    assert w.fake.preapprovals[first["id"]]["status"] == "cancelled" and second["id"] != first["id"]
    # Descartar la solicitud en curso.
    assert w.post(owner, "cancel-pending").status_code == 200
    assert w.fake.preapprovals[second["id"]]["status"] == "cancelled" and w.current(owner)["pendingPlan"] is None
    # Ya estaba pagada y no llegó el aviso: se activa en vez de cobrar otra vez.
    third = w.subscribe(owner)
    w.fake.charge(third)
    blocked = w.card(owner, "business", "tokDOBLE002", 1)
    assert blocked.status_code == 409 and "ya se renueva" in blocked.json()["detail"], blocked.text
    # Dos clics a la vez.
    for attempt in range(8):
        quick = w.owner(f"clic{attempt}@b.local")
        before = len(w.fake.preapprovals)
        with ThreadPoolExecutor(4) as pool:
            codes = sorted(r.status_code for r in pool.map(lambda n, quick=quick: w.card(quick, "business", f"tokCLIC000{n}", 1), range(4)))
        assert codes == [200, 409, 409, 409] and len(w.fake.preapprovals) == before + 1, codes


def check_lost_response(w: World) -> None:
    owner = w.owner("perdida@b.local")
    w.fake.lose_response = True
    assert w.card(owner, "business", "tokPERDIDA1", 1).status_code == 502
    w.fake.lose_response = False
    pre = list(w.fake.preapprovals.values())[-1]
    retry = w.card(owner, "business", "tokPERDIDA2", 1)
    assert retry.status_code == 409 and "procesando" in retry.json()["detail"], retry.text
    _, charge = w.fake.charge(pre)
    assert w.webhook("subscription_authorized_payment", charge).json()["result"] == "payment_applied"
    assert w.current(owner)["mercadoPagoLinked"]
    # Lo mismo con PSE/tarjeta de un mes y sin aviso: al actualizar se encuentra el pago.
    other = w.owner("perdida2@b.local")
    w.fake.lose_response = True
    assert w.pay(other, "business", {**base.PSE_FORM}).status_code == 502
    w.fake.lose_response = False
    refreshed = w.post(other, "refresh")
    assert refreshed.status_code == 200 and refreshed.json()["plan"]["id"] == "business", refreshed.text


def check_grace_and_failed_charge(w: World) -> None:
    owner = w.owner("gracia@b.local")
    pre, _ = w.active(owner)
    w.set(owner, expires_at=(NOW() - timedelta(hours=3)).isoformat(timespec="seconds"))
    assert w.current(owner)["inForce"] and not w.current(owner)["inGrace"], "el cobro normal no alarma al cliente"
    expired = NOW() - timedelta(days=2)
    w.set(owner, expires_at=expired.isoformat(timespec="seconds"), billing_day=expired.day)
    current = w.current(owner)
    assert current["inForce"] and current["inGrace"] and day(current["graceEndsAt"]) > NOW()
    _, failed = w.fake.charge(pre, "rejected")
    assert w.webhook("subscription_authorized_payment", failed).json()["result"] == "payment_rejected"
    assert w.current(owner)["paymentFailedAt"] and w.client.get("/api/subscription/features", headers=owner).json()["paymentFailedAt"]
    assert w.post(owner, "card", {"cardTokenId": "tokNUEVA001"}, "PUT").status_code == 200
    assert w.fake.sent[-1][2] == {"card_token_id": "tokNUEVA001"} and not w.current(owner)["paymentFailedAt"]
    _, ok = w.fake.charge(pre)
    w.webhook("subscription_authorized_payment", ok)
    assert base.close_to(w.current(owner)["expiresAt"], add_month(expired)), "pagar tarde no regala días"


def check_cancel_and_reactivate(w: World) -> None:
    owner = w.owner("cancela@b.local")
    assert w.post(owner, "cancel").status_code == 409, "sin renovación no hay nada que cancelar"
    pre, _ = w.active(owner)
    until = w.current(owner)["expiresAt"]
    w.fake.fail_cancel = True
    assert w.post(owner, "cancel").status_code == 502 and w.current(owner)["mercadoPagoLinked"], "no se dice cancelado si no lo está"
    w.fake.fail_cancel, w.fake.only_canceled = False, True
    billing.reconcile_subscriptions()  # reintenta solo
    w.fake.only_canceled = False
    current = w.current(owner)
    assert w.fake.preapprovals[pre["id"]]["status"] == "canceled" and not current["mercadoPagoLinked"] and current["cancelledAt"]
    assert current["inForce"] and current["expiresAt"] == until, "conserva lo pagado"
    # Cobro posterior a la cancelación: no cambia el plan y queda para reembolsar.
    late, _ = w.fake.charge(pre, when=NOW() + timedelta(minutes=5))
    assert w.webhook("payment", late).json()["result"] == "charged_after_cancel" and w.current(owner)["expiresAt"] == until
    review = w.client.get("/api/platform/subscription-payments/review", headers=w.sa).json()
    assert any(p["paymentId"] == late and p["reviewNote"] for p in review)
    # Reactivar: no cobra hoy, sino al terminar lo pagado.
    new = w.subscribe(owner)
    assert base.close_to(new["auto_recurring"]["start_date"], day(until)), new
    current = w.current(owner)
    assert current["mercadoPagoLinked"] and not current["cancelledAt"] and current["expiresAt"] == until and current["status"] == "active"
    assert w.post(owner, "cancel").status_code == 200
    w.set(owner, expires_at=(NOW() - timedelta(minutes=1)).isoformat(timespec="seconds"))
    assert w.current(owner)["plan"]["id"] == "none", "al cancelar no hay días de gracia"


def check_cancel_trial(w: World) -> None:
    owner = w.owner("prueba@b.local")
    pre = w.subscribe(owner, "entrepreneur", payer=8801)
    assert w.post(owner, "cancel").status_code == 200
    current = w.current(owner)
    assert current["onTrial"] and current["cancelledAt"] and w.fake.preapprovals[pre["id"]]["status"] == "cancelled"


def check_cancel_right_after_charge(w: World) -> None:
    for i, path in enumerate(("cancel", "cancel-pending")):
        owner = w.owner(f"justo{i}@b.local")
        pre = w.subscribe(owner)
        if i:
            w.fake.charge(pre, when=NOW() - timedelta(seconds=5))
            assert w.post(owner, path).status_code == 200
        else:  # el cobro tarda en verse: lo encuentra la conciliación
            assert w.post(owner, path).status_code == 200
            w.fake.charge(pre, when=NOW() - timedelta(seconds=5))
            billing.reconcile_subscriptions()
        current = w.current(owner)
        assert current["inForce"] and current["cancelledAt"] and not current["mercadoPagoLinked"], current


def check_inner_payment_counts_once(w: World) -> None:
    """Cada order trae un pago interno numérico con la misma referencia: sus avisos no suman otro mes."""
    owner = w.owner("interno@b.local")
    w.fake.next_payment_status = "pending"
    w.pay(owner, "business", {**base.PSE_FORM})
    order = list(w.fake.payments.values())[-1]
    w.fake.payments["777"] = {**order, "id": 777, "status": "approved", "currency_id": "COP"}
    w.webhook("payment", "777")
    assert not w.current(owner)["inForce"], "manda el estado de la order"
    order["status"] = "approved"
    assert w.webhook("payment", "777").json()["result"] == "payment_applied"
    w.webhook("order", order["id"])
    w.post(owner, "refresh")
    assert base.close_to(w.current(owner)["expiresAt"], add_month(NOW())), "un solo mes"
    del w.fake.payments["777"]
    w.fake.next_payment_status = "approved"


def check_days_carry_over(w: World) -> None:
    def change(email: str, days: int, plan: str, trial: bool = False) -> dict:
        owner = w.owner(email)
        w.pay(owner, "entrepreneur", {**base.PSE_FORM})
        until = (NOW() + timedelta(days=days)).isoformat(timespec="seconds")
        w.set(owner, expires_at=until, trial_ends_at=until if trial else None)
        assert w.pay(owner, plan, {**base.PSE_FORM}).status_code == 200
        return owner
    owner = change("suma@b.local", 15, "enterprise")
    current = w.current(owner)
    assert current["plan"]["id"] == "enterprise" and base.close_to(current["expiresAt"], add_month(NOW() + timedelta(days=15))), "15 días + el mes nuevo"
    # Si se reembolsa el plan nuevo, conserva los días que ya tenía pagados.
    last = next(p for p in w.history(owner) if p["planId"] == "enterprise")["paymentId"]
    w.client.post(f"/api/platform/subscriptions/{current['businessId']}/refund", headers=w.sa, json={"paymentId": last, "action": "refund"})
    assert base.close_to(w.current(owner)["expiresAt"], NOW() + timedelta(days=15))
    assert base.close_to(w.current(change("gratis@b.local", 15, "business", True))["expiresAt"], add_month(NOW())), "el mes gratis no se suma"
    extra = timedelta(days=300) * 39900 / 149900
    assert base.close_to(w.current(change("muchos@b.local", 331, "enterprise"))["expiresAt"], add_month(NOW() + timedelta(days=31) + extra)), "meses adelantados pasan por su valor"


def check_failed_upgrade_keeps_current_plan(w: World) -> None:
    owner = w.owner("subida@b.local")
    w.active(owner)
    upgrade = w.subscribe(owner, "enterprise")
    _, charge = w.fake.charge(upgrade, "rejected")
    w.webhook("subscription_authorized_payment", charge)
    current = w.current(owner)
    assert current["plan"]["id"] == "business" and current["mercadoPagoLinked"] and not current["paymentFailedAt"]
    assert w.post(owner, "cancel-pending").status_code == 200 and w.current(owner)["pendingPlan"] is None
    assert w.fake.preapprovals[upgrade["id"]]["status"] == "cancelled" and w.current(owner)["mercadoPagoLinked"]


def check_payment_unlocks_benefits(w: World) -> None:
    """Del pago al beneficio: funciones, usuarios y productos de cada plan, y solo lectura al terminar."""
    owner = w.owner("beneficios@b.local")
    call = lambda method, path, body=None: w.client.request(method, f"/api/{path}", headers=owner, json=body).status_code  # noqa: E731
    features = {"pos": True, "inventory": True}
    assert call("PUT", "business/config", {"type": "warehouse", "name": "Bodega Ana", "currency": "COP", "taxRate": 0.19, "features": features}) == 200
    product = lambda n: call("POST", "products", {"name": f"P{n}", "sku": f"SKU-{n}", "category": "Otros", "price": 1000, "cost": 500, "stock": 1, "minStock": 0})  # noqa: E731
    user = lambda n: call("POST", "users", {"name": f"Empleado {n}", "email": f"emp{n}@b.local", "password": base.PASSWORD, "role": "cashier"})  # noqa: E731
    assert product(0) == 402, "sin plan no se registra nada"
    users = 1
    for n, (plan, seats, purchasing, transfers) in enumerate((("entrepreneur", 3, 402, 402), ("business", 10, 200, 402), ("enterprise", 25, 200, 200)), 1):
        router.checkouts_by_business.reset()
        assert w.pay(owner, plan, {**base.PSE_FORM}).json()["plan"]["id"] == plan
        assert product(n) == 201 and call("GET", "inventory/purchase-orders") == purchasing and call("GET", "inventory/transfers") == transfers
        while users < seats:
            users += 1
            assert user(users) == 201, (plan, users)
        assert user(99) == 409, f"{plan} permite {seats} usuarios"
    with connection() as conn:
        limit = conn.execute("SELECT COUNT(*) FROM products WHERE business_id=?", (w.current(owner)["businessId"],)).fetchone()[0]
    plans = config.SUBSCRIPTION_PLANS["enterprise"]
    original, plans["maxProducts"] = plans["maxProducts"], limit
    assert product(50) == 409, "respeta el tope de productos"
    plans["maxProducts"] = original
    w.set(owner, expires_at=(NOW() - timedelta(days=6)).isoformat(timespec="seconds"))
    assert product(51) == 402 and call("GET", "products") == 200, "al vencer queda en solo lectura, sin perder datos"


def check_refunds(w: World) -> None:
    owner = w.owner("reembolso@b.local")
    pre, payment = w.active(owner)
    business = w.current(owner)["businessId"]
    thief = w.owner("ajeno@b.local")
    ask = {"paymentId": payment, "reason": "Pagué por error"}
    assert w.post(thief, "refund-request", ask).status_code == 404
    assert w.post(owner, "refund-request", ask).json()[0]["refundStatus"] == "requested"
    assert w.post(owner, "refund-request", ask).status_code == 409
    url = f"/api/platform/subscriptions/{business}/refund"
    body = {"paymentId": payment, "action": "refund"}
    assert w.client.post(url, headers=owner, json=body).status_code == 403
    other = f"/api/platform/subscriptions/{w.current(thief)['businessId']}/refund"
    assert w.client.post(other, headers=w.sa, json=body).status_code == 404, "el pago debe ser de ese negocio"
    w.fake.refund_fails = True
    assert w.client.post(url, headers=w.sa, json=body).status_code == 422 and w.current(owner)["inForce"]
    w.fake.refund_fails, w.fake.refund_async = False, True
    assert w.client.post(url, headers=w.sa, json=body).json()["result"] == "processing"
    assert w.current(owner)["inForce"], "el mes se quita cuando el reembolso se confirma"
    w.fake.payments[payment]["status"] = "refunded"
    w.fake.refund_async = False
    billing.reconcile_subscriptions()
    current = w.current(owner)
    assert not current["inForce"] and not current["mercadoPagoLinked"] and w.fake.preapprovals[pre["id"]]["status"] == "cancelled"
    assert w.history(owner)[0]["status"] == "refunded" and w.history(owner)[0]["refundStatus"] == "done"
    # El recurso del cobro recurrente sigue diciendo «approved»: no revive el plan.
    w.webhook("subscription_authorized_payment", next(c for c in w.fake.charges if w.fake.charges[c]["payment"]["id"] == int(payment)))
    assert not w.current(owner)["inForce"] and w.history(owner)[0]["status"] == "refunded"
    # Dos meses pagos y se devuelve uno: queda el otro.
    two = w.owner("dosmeses@b.local")
    for _ in range(2):
        router.checkouts_by_business.reset()
        assert w.pay(two, "business", {**base.PSE_FORM}).status_code == 200
    last = w.history(two)[0]["paymentId"]
    assert w.client.post(f"/api/platform/subscriptions/{w.current(two)['businessId']}/refund", headers=w.sa, json={"paymentId": last, "action": "refund"}).json()["result"] == "refunded"
    assert w.current(two)["inForce"] and base.close_to(w.current(two)["expiresAt"], add_month(NOW()), 4 * 86400)


def check_chargeback(w: World) -> None:
    owner = w.owner("contracargo@b.local")
    pre, payment = w.active(owner)
    w.fake.payments[payment].update(status="charged_back", status_detail="in_process")
    w.fake.chargebacks["cb1"] = [int(payment)]
    assert w.webhook("topic_chargebacks_wh", "cb1").json()["result"] == "payment_charged_back"
    assert not w.current(owner)["inForce"] and w.fake.preapprovals[pre["id"]]["status"] == "cancelled"


def check_pending_ticket(w: World) -> None:
    owner = w.owner("efecty@b.local")
    w.fake.next_payment_status = "pending"
    assert w.pay(owner, "business", {**base.PSE_FORM, "payment_method_id": "efecty"}).status_code == 200
    ticket = w.history(owner)[0]
    assert ticket["status"] == "pending" and ticket["ticketUrl"].startswith("https://")
    assert w.post(owner, "cancel-pending").status_code == 200 and w.history(owner)[0]["status"] == "cancelled"
    # Si lo pagó antes de anularlo, se aplica.
    w.pay(owner, "business", {**base.PSE_FORM, "payment_method_id": "efecty"})
    w.fake.payments[next(p for p in w.history(owner) if p["status"] == "pending")["paymentId"]]["status"] = "approved"
    assert w.post(owner, "cancel-pending").status_code == 200 and w.current(owner)["plan"]["id"] == "business"
    w.fake.next_payment_status = "approved"


def check_price_change_keeps_customers(w: World) -> None:
    owner = w.owner("precio@b.local")
    pre, _ = w.active(owner)
    plan = config.SUBSCRIPTION_PLANS["business"]
    plan["priceCOP"] = 99900
    try:
        _, charge = w.fake.charge(pre, reference=False)
        assert w.webhook("subscription_authorized_payment", charge).json()["result"] == "payment_applied"
    finally:
        plan["priceCOP"] = 79900


def check_bad_credentials(w: World) -> None:
    original, mp._transport = mp._transport, httpx.MockTransport(lambda r: httpx.Response(401, json={"message": "Unauthorized use of live credentials"}))
    try:
        response = w.pay(w.owner("llaves@b.local"), "business", {**base.PSE_FORM})
        assert response.status_code == 503 and "no se hizo ningún cobro" in response.json()["detail"], response.text
    finally:
        mp._transport = original


def check_lost_webhooks(w: World) -> None:
    many = {"id": "preMUCHOS", "external_reference": None, "auto_recurring": {"transaction_amount": 79900}}
    for _ in range(30):
        w.fake.charge(many)
    assert len(mp.search_authorized_payments("preMUCHOS")) == 30, "lee todas las páginas de cobros"
    owner = w.owner("sinaviso@b.local")
    pre = w.subscribe(owner)
    w.fake.charge(pre)
    billing.reconcile_subscriptions()
    assert w.current(owner)["plan"]["id"] == "business" and w.current(owner)["mercadoPagoLinked"]


def check_emails(w: World) -> None:
    sent = []

    class Server:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def send_message(self, message):
            sent.append((message["To"], message["Subject"], message.get_content()))

    config.SMTP_HOST, config.SMTP_FROM, original = "smtp.test", "pagos@managerstock.test", billing_emails._smtp
    billing_emails._smtp = Server
    try:
        owner = w.owner("correo@b.local")
        assert w.pay(owner, "business", {**base.PSE_FORM}).status_code == 200
        w.set(owner, expires_at=(NOW() + timedelta(days=2)).isoformat(timespec="seconds"))
        billing.reconcile_subscriptions()
        billing.reconcile_subscriptions()
        subjects = [s for to, s, _ in sent if to == "correo@b.local"]
        assert subjects == ["Recibimos tu pago · Manager Stock", "Tu plan está por vencer · Manager Stock"], subjects
        assert "$79.900" in sent[0][2]
    finally:
        config.SMTP_HOST, billing_emails._smtp = "", original


def run() -> None:
    fake = Fake()
    mp._transport = httpx.MockTransport(fake.handler)
    config.MERCADOPAGO_ACCESS_TOKEN, config.MERCADOPAGO_WEBHOOK_SECRET = base.TOKEN, base.SECRET
    config.MERCADOPAGO_PUBLIC_KEY, config.PUBLIC_APP_URL = base.PUBLIC_KEY, "https://app.managerstock.test"
    check_calendar()
    with TestClient(app) as client:
        with connection() as conn:
            conn.execute("INSERT INTO auth_users (id,business_id,full_name,email,password_hash,role) VALUES ('SA-B',NULL,'Plataforma','sa@b.local',?,'superadmin')", (hash_password(base.PASSWORD),))
        world = World(client, fake)
        world.sa = {"Authorization": "Bearer " + client.post("/api/auth/login", json={"email": "sa@b.local", "password": base.PASSWORD}).json()["access_token"]}
        for check in (check_any_webhook_order, check_no_double_subscription, check_lost_response, check_grace_and_failed_charge, check_cancel_and_reactivate,
                      check_cancel_trial, check_cancel_right_after_charge, check_inner_payment_counts_once, check_days_carry_over, check_failed_upgrade_keeps_current_plan, check_payment_unlocks_benefits, check_refunds, check_chargeback, check_pending_ticket, check_price_change_keeps_customers, check_lost_webhooks, check_bad_credentials, check_emails):
            check(world)
    print("OK: avisos en cualquier orden, sin doble cobro, respuestas perdidas, gracia, cancelación, reembolsos, contracargos, comprobantes, precios, conciliación y correos.")
    base.TEMP.cleanup()


if __name__ == "__main__":
    run()
