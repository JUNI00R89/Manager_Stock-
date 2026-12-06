"""Suscripciones: solicitudes, renovaciones mensuales, vencimientos y pagos duplicados."""
from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEMP = tempfile.TemporaryDirectory(prefix="manager-stock-subscriptions-test-")
os.environ["MANAGER_STOCK_DB"] = str(Path(TEMP.name) / "manager_stock_test.db")
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402
from backend.core import rate_limit  # noqa: E402
from backend.main import app, connection, hash_password  # noqa: E402
from backend.services.subscriptions import add_month  # noqa: E402

PASSWORD = "PruebaSegura123!"


def parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def close_to(actual: str, expected: datetime, seconds: int = 120) -> bool:
    return abs((parse(actual) - expected).total_seconds()) <= seconds


class World:
    def __init__(self, client: TestClient):
        self.client = client
        with connection() as conn:
            conn.execute("INSERT INTO auth_users (id,business_id,full_name,email,password_hash,role) VALUES ('SA-SUBS',NULL,'Plataforma','sa@subs.local',?,'superadmin')", (hash_password(PASSWORD),))
        self.sa = self.login("sa@subs.local")

    def login(self, email: str) -> dict:
        response = self.client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    def new_owner(self, email: str) -> tuple[dict, str]:
        rate_limit.reset_all()
        response = self.client.post("/api/auth/register", json={"name": "Dueña", "email": email, "password": PASSWORD})
        assert response.status_code == 201, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}, response.json()["user"]["businessId"]

    def request(self, owner: dict, plan_id: str) -> dict:
        response = self.client.put("/api/subscription", headers=owner, json={"planId": plan_id})
        assert response.status_code == 200, response.text
        return response.json()

    def platform(self, business_id: str, **body):
        return self.client.patch(f"/api/platform/subscriptions/{business_id}", headers=self.sa, json=body)

    def current(self, owner: dict) -> dict:
        return self.client.get("/api/subscription", headers=owner).json()

    @staticmethod
    def set_expiry(business_id: str, when: datetime) -> None:
        with connection() as conn:
            conn.execute("UPDATE business_subscriptions SET expires_at=?,billing_day=? WHERE business_id=?", (when.isoformat(timespec="seconds"), when.day, business_id))


def check_first_payment(world: World) -> None:
    owner, business = world.new_owner("primero@subs.local")
    pending = world.request(owner, "business")
    assert pending["status"] == "pending_payment" and pending["plan"]["id"] == "none", "a first request must not unlock the paid plan"
    assert pending["checkoutUrl"] is None, "without a configured link the request stays manual"
    response = world.platform(business, action="confirm_payment", paymentReference="MP-0001")
    assert response.status_code == 200, response.text
    active = response.json()
    assert active["plan"]["id"] == "business" and active["status"] == "active"
    assert close_to(active["expiresAt"], add_month(datetime.now(timezone.utc)))


def check_early_renewal_keeps_plan_and_days(world: World) -> None:
    owner, business = world.new_owner("renueva@subs.local")
    world.request(owner, "business")
    assert world.platform(business, action="confirm_payment", paymentReference="MP-0101").status_code == 200
    expiry = datetime.now(timezone.utc) + timedelta(days=10)
    world.set_expiry(business, expiry)

    pending = world.request(owner, "business")
    assert pending["status"] == "pending_payment"
    assert pending["plan"]["id"] == "business" and pending["plan"]["maxProducts"] == 5000, "requesting a renewal must not downgrade the plan in force"

    renewed = world.platform(business, action="confirm_payment", paymentReference="MP-0102").json()
    assert renewed["plan"]["id"] == "business" and renewed["status"] == "active"
    assert close_to(renewed["expiresAt"], add_month(expiry)), f"early renewal must add one month to the current expiry: {renewed['expiresAt']}"


def check_monthly_renew_and_duplicates(world: World) -> None:
    owner, business = world.new_owner("mensual@subs.local")
    world.request(owner, "entrepreneur")
    assert world.platform(business, action="confirm_payment", paymentReference="MP-0201").status_code == 200
    expiry = datetime.now(timezone.utc) + timedelta(days=3)
    world.set_expiry(business, expiry)

    # El cobro automático del mes se registra sin que el propietario lo pida.
    response = world.platform(business, action="renew", paymentReference="MP-0202")
    assert response.status_code == 200, response.text
    assert response.json()["plan"]["id"] == "entrepreneur"
    assert close_to(response.json()["expiresAt"], add_month(expiry))

    # La misma referencia no puede sumar otro mes, ni en este negocio ni en otro.
    duplicate = world.platform(business, action="renew", paymentReference="MP-0202")
    assert duplicate.status_code == 409, duplicate.text
    assert close_to(world.current(owner)["expiresAt"], add_month(expiry)), "a rejected duplicate must not change the expiry"
    _, other_business = world.new_owner("otro@subs.local")
    assert world.platform(other_business, action="renew", planId="business", paymentReference="MP-0202").status_code == 409
    # Same reference typed differently (case, spaces) is still the same payment.
    assert world.platform(business, action="renew", paymentReference="mp 0202").status_code == 409

    # Renewing while a plan-change request is pending would silently drop the request.
    world.request(owner, "business")
    blocked = world.platform(business, action="renew", paymentReference="MP-0203")
    assert blocked.status_code == 409, blocked.text
    assert world.current(owner)["pendingPlan"]["id"] == "business", "the pending request survives"
    assert world.platform(business, action="cancel_request").status_code == 200

    listed = {item["businessId"]: item for item in world.client.get("/api/platform/subscriptions", headers=world.sa).json()}
    assert listed[business]["lastPayment"]["paymentReference"] == "MP-0202"
    assert listed[business]["lastPayment"]["amountCOP"] == 39900


def check_expiry_while_renewal_pending(world: World) -> None:
    owner, business = world.new_owner("vencida@subs.local")
    world.request(owner, "business")
    assert world.platform(business, action="confirm_payment", paymentReference="MP-0301").status_code == 200
    world.request(owner, "business")
    world.set_expiry(business, datetime.now(timezone.utc) - timedelta(days=5, minutes=1))

    lapsed = world.current(owner)
    assert lapsed["plan"]["id"] == "none", "an expired plan must not stay in force while the renewal is pending"
    assert lapsed["status"] == "pending_payment" and lapsed["pendingPlan"]["id"] == "business", "the renewal request must survive expiry"

    renewed = world.platform(business, action="confirm_payment", paymentReference="MP-0302").json()
    assert renewed["plan"]["id"] == "business"
    assert close_to(renewed["expiresAt"], add_month(datetime.now(timezone.utc))), "a lapsed plan restarts from today"


def check_renew_after_expiry_uses_last_plan(world: World) -> None:
    owner, business = world.new_owner("tarde@subs.local")
    world.request(owner, "enterprise")
    assert world.platform(business, action="confirm_payment", paymentReference="MP-0401").status_code == 200
    world.set_expiry(business, datetime.now(timezone.utc) - timedelta(days=6))
    assert world.current(owner)["status"] == "expired"

    renewed = world.platform(business, action="renew", paymentReference="MP-0402")
    assert renewed.status_code == 200, renewed.text
    assert renewed.json()["plan"]["id"] == "enterprise" and renewed.json()["status"] == "active"


def check_renew_validation_and_cancel(world: World) -> None:
    owner, business = world.new_owner("validar@subs.local")
    assert world.platform(business, action="renew", paymentReference="MP-0501").status_code == 422, "a never-paid business needs an explicit plan"
    assert world.platform(business, action="renew", planId="business", paymentReference="abc").status_code == 422, "short references are rejected"
    assert world.platform(business, action="renew", planId="business", paymentReference="MP-0502").status_code == 200

    before = world.current(owner)
    world.request(owner, "enterprise")
    cancelled = world.platform(business, action="cancel_request").json()
    assert cancelled["plan"]["id"] == "business" and cancelled["status"] == "active" and cancelled["pendingPlan"] is None
    assert cancelled["expiresAt"] == before["expiresAt"], "cancelling a request must keep the plan and expiry in force"
    assert world.platform(business, action="cancel_request").status_code == 409

    # Un plan distinto empieza hoy; no se arrastran días de otro plan.
    upgraded_owner_request = world.request(owner, "enterprise")
    assert upgraded_owner_request["plan"]["id"] == "business"
    upgraded = world.platform(business, action="confirm_payment", paymentReference="MP-0503").json()
    assert upgraded["plan"]["id"] == "enterprise"
    assert close_to(upgraded["expiresAt"], add_month(datetime.now(timezone.utc)))

    assert world.client.patch(f"/api/platform/subscriptions/{business}", headers=owner, json={"action": "renew", "planId": "business", "paymentReference": "MP-0504"}).status_code == 403


def check_public_plans_and_no_free(world: World) -> None:
    plans = world.client.get("/api/subscription/plans").json()
    assert [plan["id"] for plan in plans] == ["entrepreneur", "business", "enterprise"], "there is no free plan"
    assert all("paymentUrl" not in plan for plan in plans), "payment links are only handed out to a logged-in owner"
    trial = {plan["id"]: plan["trialDays"] for plan in plans}
    assert trial == {"entrepreneur": 30, "business": 0, "enterprise": 0}, "only the cheapest plan has the 1-month trial"
    features = {plan["id"]: set(plan["features"]) for plan in plans}
    assert features["entrepreneur"] < features["business"] < features["enterprise"], "each plan includes the previous one"

    owner, _ = world.new_owner("sinplan@subs.local")
    assert world.client.put("/api/subscription", headers=owner, json={"planId": "free"}).status_code == 422
    current = world.current(owner)
    assert current["plan"]["id"] == "none" and current["inForce"] is False and current["trialAvailable"] is True
    info = world.client.get("/api/subscription/features", headers=owner).json()
    assert info["planId"] == "none" and info["features"] == []


def check_payment_links(world: World) -> None:
    from backend.core import config
    from backend.services import mercadopago as mp

    good = "https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=2c938084726fca480172750000000000"
    assert mp.parse_plan_link("  " + good + "  ")["mpPlanId"] == "2c938084726fca480172750000000000"
    for bad in ("javascript:alert(1)", "http://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=2c938084726fca48",
                "https://mercadopago.com.co.evil.example/subscriptions/checkout?preapproval_plan_id=2c938084726fca48",
                "https://user:pass@www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=2c938084726fca48",
                "https://www.mercadopago.com.co/subscriptions/checkout", "https://www.mercadopago.com.co/x?preapproval_plan_id=../../a"):
        assert mp.parse_plan_link(bad) is None, bad

    original = dict(config.SUBSCRIPTION_PAYMENT_LINKS)
    try:
        config.SUBSCRIPTION_PAYMENT_LINKS.update({"entrepreneur": good, "entrepreneur_no_trial": "", "business": "javascript:alert(1)", "enterprise": ""})
        owner, business = world.new_owner("links@subs.local")
        response = world.request(owner, "entrepreneur")
        assert response["checkoutUrl"].startswith(good + "&external_reference=CHK"), response["checkoutUrl"]
        assert business not in response["checkoutUrl"], "the business id is never exposed in the link"
        assert response["checkoutWithTrial"] is True
        assert world.request(owner, "business")["checkoutUrl"] is None, "invalid links are never handed out"
    finally:
        config.SUBSCRIPTION_PAYMENT_LINKS.clear()
        config.SUBSCRIPTION_PAYMENT_LINKS.update(original)


def run() -> None:
    with TestClient(app) as client:
        world = World(client)
        check_public_plans_and_no_free(world)
        check_payment_links(world)
        check_first_payment(world)
        check_early_renewal_keeps_plan_and_days(world)
        check_monthly_renew_and_duplicates(world)
        check_expiry_while_renewal_pending(world)
        check_renew_after_expiry_uses_last_plan(world)
        check_renew_validation_and_cancel(world)
    print("OK: first payment, early renewal keeps plan and days, monthly renew, duplicate references, expiry with pending renewal, late renewal, validation and cancel.")
    TEMP.cleanup()


if __name__ == "__main__":
    run()
