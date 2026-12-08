from __future__ import annotations

import calendar
import logging
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from backend.core.config import NO_PLAN_ID, SUBSCRIPTION_PLANS
from backend.core.db import connection, timestamp_iso
from backend.core.plans import GRACE_DAYS, PLAN_IN_FORCE_STATES, effective_plan_id, parse_utc, plan_record
from backend.services import mercadopago as mp
from backend.services.billing_emails import queue_billing_email

logger = logging.getLogger("manager_stock.subscriptions")

CHECKOUT_INTENT_HOURS = 48
MP_RECORDED_BY = "mercadopago"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat(timespec="seconds")


def add_month(start: datetime, billing_day: int | None = None) -> datetime:
    """Un mes calendario después, como cobra Mercado Pago. billing_day conserva el día (31 ene → 28 feb → 31 mar)."""
    year, month = (start.year + 1, 1) if start.month == 12 else (start.year, start.month + 1)
    day = min(billing_day or start.day, calendar.monthrange(year, month)[1])
    return start.replace(year=year, month=month, day=day)


def plan_in_force(row: sqlite3.Row) -> str:
    return effective_plan_id(row["plan_id"], row["status"], row["expires_at"], cancelled_at=row["cancelled_at"])


def _row(conn: sqlite3.Connection, business_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
    if not row:
        conn.execute("INSERT INTO business_subscriptions (business_id,plan_id,status) VALUES (?, ?, 'active') ON CONFLICT DO NOTHING", (business_id, NO_PLAN_ID))
        row = conn.execute("SELECT * FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
    return row


def trial_available(conn: sqlite3.Connection, business_id: str) -> bool:
    """La prueba gratis es una sola vez por negocio (y por pagador, ver _grant_trial)."""
    if conn.execute("SELECT 1 FROM subscription_trials WHERE business_id=?", (business_id,)).fetchone():
        return False
    # Un negocio que ya pagó alguna vez tampoco recibe prueba.
    return not conn.execute("SELECT 1 FROM subscription_payments WHERE business_id=?", (business_id,)).fetchone()


def subscription_for_business(conn: sqlite3.Connection, business_id: str) -> dict:
    row = _row(conn, business_id)
    effective = plan_in_force(row)
    if effective == NO_PLAN_ID and row["plan_id"] in SUBSCRIPTION_PLANS and row["status"] in PLAN_IN_FORCE_STATES:
        # El plan venció: se normaliza el registro (falla cerrado ante fechas inválidas).
        now = _iso(_now())
        if row["status"] == "pending_payment":
            # Venció con una renovación pendiente: queda sin plan pero la solicitud sigue viva.
            conn.execute("UPDATE business_subscriptions SET plan_id=?,expires_at=NULL,trial_ends_at=NULL,updated_at=? WHERE business_id=?", (NO_PLAN_ID, now, business_id))
        else:
            conn.execute("UPDATE business_subscriptions SET plan_id=?,status='expired',pending_plan_id=NULL,trial_ends_at=NULL,updated_at=? WHERE business_id=?", (NO_PLAN_ID, now, business_id))
        row = conn.execute("SELECT * FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
    plan = plan_record(effective)
    pending = SUBSCRIPTION_PLANS.get(row["pending_plan_id"]) if row["pending_plan_id"] else None
    trial_end = parse_utc(row["trial_ends_at"])
    on_trial = bool(trial_end and effective != NO_PLAN_ID and trial_end > _now())
    expires = parse_utc(row["expires_at"])
    # El cobro automático normal tarda unas horas: ese primer día no se le dice al cliente que su plan venció.
    charging = bool(row["mp_preapproval_id"] and not row["payment_failed_at"])
    link = conn.execute("SELECT next_charge_at FROM mp_preapprovals WHERE preapproval_id=?", (row["mp_preapproval_id"],)).fetchone() if row["mp_preapproval_id"] else None
    next_charge = parse_utc(link["next_charge_at"]) if link else None
    in_grace = bool(effective != NO_PLAN_ID and expires and expires + timedelta(days=1 if charging else 0) <= _now())
    return {
        "businessId": business_id, "plan": plan, "status": row["status"], "pendingPlan": pending,
        "inForce": effective != NO_PLAN_ID, "features": list(plan["features"]),
        "onTrial": on_trial, "trialEndsAt": timestamp_iso(row["trial_ends_at"]) if on_trial else None,
        "trialAvailable": trial_available(conn, business_id),
        "mercadoPagoLinked": bool(row["mp_preapproval_id"]),
        "nextChargeAt": _iso(next_charge) if next_charge and next_charge > _now() else None,
        "inGrace": in_grace, "graceEndsAt": _iso(expires + timedelta(days=GRACE_DAYS)) if in_grace else None,
        "cancelledAt": timestamp_iso(row["cancelled_at"]) if effective != NO_PLAN_ID else None,
        "paymentFailedAt": timestamp_iso(row["payment_failed_at"]),
        "startedAt": timestamp_iso(row["started_at"]), "expiresAt": timestamp_iso(row["expires_at"]) if row["expires_at"] else None,
        "updatedAt": timestamp_iso(row["updated_at"]),
    }


def last_payment(conn: sqlite3.Connection, business_id: str) -> dict | None:
    row = conn.execute(
        "SELECT plan_id,amount_cop,payment_reference,period_start,period_end,created_at FROM subscription_payments WHERE business_id=? AND refunded_at IS NULL ORDER BY created_at DESC, rowid DESC LIMIT 1",
        (business_id,),
    ).fetchone()
    if not row:
        return None
    return {"planId": row["plan_id"], "amountCOP": row["amount_cop"], "paymentReference": row["payment_reference"],
            "periodStart": timestamp_iso(row["period_start"]), "periodEnd": timestamp_iso(row["period_end"]), "createdAt": timestamp_iso(row["created_at"])}


def _carried_time(row: sqlite3.Row, new_plan: dict, now: datetime) -> timedelta:
    """Días ya pagados del plan anterior que pasan al nuevo.

    Hasta 31 días pasan uno a uno. Lo que exceda (varios meses pagados por adelantado) pasa según su
    valor: así nadie pierde plata ni acumula meses baratos para volverlos del plan más caro. El mes gratis no cuenta.
    """
    old_plan, expires = SUBSCRIPTION_PLANS.get(plan_in_force(row)), parse_utc(row["expires_at"])
    if not old_plan or row["trial_ends_at"] or not expires or expires <= now:
        return timedelta(0)
    left, month = expires - now, timedelta(days=31)
    return min(left, month) + max(left - month, timedelta(0)) * old_plan["priceCOP"] / new_plan["priceCOP"]


def apply_verified_payment(conn: sqlite3.Connection, business_id: str, plan_id: str, payment_reference: str, recorded_by: str | None,
                           amount_cop: int | None = None) -> dict:
    """Registra un cobro verificado y extiende la vigencia. Debe llamarse dentro de una transacción.

    Si el negocio ya tiene ese mismo plan vigente (o está en días de gracia), el nuevo mes empieza
    cuando vence el actual: pagar antes no hace perder días y pagar tarde no los regala. Si cambia
    de plan, el nuevo rige desde ya y los días pagados que le quedaban se suman (ver _carried_time).
    """
    plan = SUBSCRIPTION_PLANS.get(plan_id)
    if not plan:
        raise HTTPException(422, "Solo se pueden registrar pagos de planes de pago.")
    # Case, spaces and dashes are typing noise: "mp 0202" is the same payment as "MP-0202".
    reference = payment_reference.strip()
    reference_key = re.sub(r"[\s-]+", "", reference).upper()
    if len(reference_key) < 4:
        raise HTTPException(422, "Registra una referencia de pago verificada antes de activar el plan.")
    if conn.execute("SELECT 1 FROM subscription_payments WHERE upper(replace(replace(payment_reference,' ',''),'-',''))=?", (reference_key,)).fetchone():
        raise HTTPException(409, "Esa referencia de pago ya se registró. Cada cobro solo puede sumar un periodo.")

    subscription_for_business(conn, business_id)  # normaliza vencimientos antes de calcular
    row = conn.execute("SELECT * FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
    now = _now()
    current_expiry = parse_utc(row["expires_at"])
    same_plan_in_force = current_expiry is not None and plan_in_force(row) == plan_id
    period_start = current_expiry if same_plan_in_force else now + _carried_time(row, plan, now)
    billing_day = (row["billing_day"] if same_plan_in_force else None) or period_start.day
    period_end = add_month(period_start, billing_day)
    started_at = row["started_at"] if same_plan_in_force else _iso(now)
    # Si había otra solicitud pendiente distinta a este plan, se conserva.
    keep_pending = row["pending_plan_id"] if row["pending_plan_id"] and row["pending_plan_id"] != plan_id else None

    conn.execute(
        "INSERT INTO subscription_payments (id,business_id,plan_id,amount_cop,payment_reference,period_start,period_end,recorded_by) VALUES (?,?,?,?,?,?,?,?)",
        (f"SPAY-{uuid.uuid4().hex[:12].upper()}", business_id, plan_id, amount_cop if amount_cop is not None else plan["priceCOP"], reference,
         _iso(period_start), _iso(period_end), recorded_by),
    )
    conn.execute(
        "UPDATE business_subscriptions SET plan_id=?,status=?,pending_plan_id=?,started_at=?,expires_at=?,trial_ends_at=NULL,billing_day=?,"
        "cancelled_at=NULL,payment_failed_at=NULL,updated_at=? WHERE business_id=?",
        (plan_id, "pending_payment" if keep_pending else "active", keep_pending, started_at, _iso(period_end), billing_day, _iso(now), business_id),
    )
    queue_billing_email(conn, business_id, "payment_approved", reference_key, plan=plan["name"], amount=amount_cop if amount_cop is not None else plan["priceCOP"], until=period_end)
    return {"planId": plan_id, "paymentReference": reference, "periodStart": _iso(period_start),
            "periodEnd": _iso(period_end), "extendedFromPreviousExpiry": same_plan_in_force}


# --- Mercado Pago -------------------------------------------------------------------

def create_checkout_intent(conn: sqlite3.Connection, business_id: str, plan_id: str, created_by: str | None) -> dict | None:
    """Crea el intento de pago y devuelve {"id", "url", "withTrial"}; None si el plan no tiene link."""
    with_trial = plan_id == "entrepreneur" and trial_available(conn, business_id)
    link_key = ("entrepreneur" if with_trial else "entrepreneur_no_trial") if plan_id == "entrepreneur" else plan_id
    link = mp.configured_link(link_key)
    if not link:
        return None
    intent_id = new_intent(conn, business_id, plan_id, with_trial, created_by)
    return {"id": intent_id, "url": mp.checkout_url(link, intent_id), "withTrial": with_trial}


def new_intent(conn: sqlite3.Connection, business_id: str, plan_id: str, with_trial: bool, created_by: str | None, channel: str = "link") -> str:
    """Intento de pago: su id aleatorio viaja como external_reference y liga el pago a este negocio y plan."""
    intent_id = "CHK" + secrets.token_hex(16)
    now = _now()
    conn.execute(
        "INSERT INTO subscription_checkout_intents (id,business_id,plan_id,with_trial,created_by,created_at,expires_at,channel,amount_cop) VALUES (?,?,?,?,?,?,?,?,?)",
        (intent_id, business_id, plan_id, int(with_trial), created_by, _iso(now), _iso(now + timedelta(hours=CHECKOUT_INTENT_HOURS)), channel,
         SUBSCRIPTION_PLANS[plan_id]["priceCOP"]),
    )
    return intent_id


def open_intent(conn: sqlite3.Connection, business_id: str, plan_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM subscription_checkout_intents WHERE business_id=? AND plan_id=? AND expires_at>? ORDER BY created_at DESC LIMIT 1",
        (business_id, plan_id, _iso(_now())),
    ).fetchone()


def intent_by_reference(conn: sqlite3.Connection, reference: object) -> sqlite3.Row | None:
    ref = mp.valid_id(reference)
    if not ref or not ref.startswith("CHK"):
        return None
    return conn.execute("SELECT * FROM subscription_checkout_intents WHERE id=? AND expires_at>?", (ref, _iso(_now()))).fetchone()


def _amount(value: object) -> float | None:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return number if number == number and number >= 0 else None  # descarta NaN


def validate_preapproval(pre: dict, known: sqlite3.Row | None = None, intent: sqlite3.Row | None = None) -> dict:
    """Comprueba que la suscripción consultada a Mercado Pago coincide con un plan nuestro.

    `known` es la fila de mp_preapprovals. Si la creó este backend (formulario propio), el plan y la
    prueba salen de ahí; si la respuesta de creación se perdió, salen del intento de pago (`intent`).
    """
    mapped = mp.plan_for_mp_plan(pre.get("preapproval_plan_id"))
    if not mapped and known is not None and known["plan_id"] in SUBSCRIPTION_PLANS and known["created_here"]:
        mapped = (known["plan_id"], bool(known["has_trial"]))
    if not mapped and known is None and intent is not None and intent["channel"] == "card" and not pre.get("preapproval_plan_id"):
        mapped = (intent["plan_id"], bool(intent["with_trial"]))
    if not mapped:
        raise HTTPException(422, "La suscripción de Mercado Pago no corresponde a ningún plan configurado de Manager Stock.")
    plan_id, link_with_trial = mapped
    # Quien ya estaba suscrito conserva el precio con el que se suscribió aunque el plan suba.
    expected = (known["amount_cop"] if known is not None else None) or (intent["amount_cop"] if intent is not None and intent["plan_id"] == plan_id else None) \
        or SUBSCRIPTION_PLANS[plan_id]["priceCOP"]
    recurring = pre.get("auto_recurring") if isinstance(pre.get("auto_recurring"), dict) else {}
    amount = _amount(recurring.get("transaction_amount"))
    currency = str(recurring.get("currency_id") or "").upper()
    if currency != "COP" or amount is None or abs(amount - expected) > 0.5:
        raise HTTPException(422, "El valor o la moneda de la suscripción de Mercado Pago no coincide con el plan.")
    # Mercado Pago marca free_trial en toda suscripción con primer cobro futuro (también al reactivar):
    # solo vale para los planes del panel; en las propias manda lo que registró este backend.
    has_trial = link_with_trial or bool(pre.get("preapproval_plan_id") and recurring.get("free_trial"))
    payer = mp.payer_key(pre.get("payer_id"))
    return {"id": str(pre["id"]), "planId": plan_id, "mpPlanId": str(pre.get("preapproval_plan_id")), "status": mp.normal_status(pre.get("status")),
            "amountCOP": int(round(amount)), "hasTrial": has_trial, "payerKey": payer, "externalReference": pre.get("external_reference")}


def _grant_trial(conn: sqlite3.Connection, business_id: str, info: dict) -> bool:
    plan = SUBSCRIPTION_PLANS[info["planId"]]
    if not plan["trialDays"] or not info["hasTrial"] or not trial_available(conn, business_id):
        return False
    if info["payerKey"] and conn.execute("SELECT 1 FROM subscription_trials WHERE payer_key=?", (info["payerKey"],)).fetchone():
        return False  # esa cuenta de Mercado Pago ya usó la prueba en otro negocio
    if plan_in_force(_row(conn, business_id)) != NO_PLAN_ID:
        return False  # la prueba es para quien no tiene plan; con plan vigente se espera el cobro
    now = _now()
    ends = now + timedelta(days=plan["trialDays"])
    conn.execute("INSERT INTO subscription_trials (business_id,payer_key,preapproval_id,plan_id,granted_at,ends_at) VALUES (?,?,?,?,?,?)",
                 (business_id, info["payerKey"], info["id"], info["planId"], _iso(now), _iso(ends)))
    conn.execute(
        "UPDATE business_subscriptions SET plan_id=?,status='active',pending_plan_id=NULL,started_at=?,expires_at=?,trial_ends_at=?,mp_preapproval_id=?,"
        "billing_day=?,cancelled_at=NULL,payment_failed_at=NULL,updated_at=? WHERE business_id=?",
        (info["planId"], _iso(now), _iso(ends), _iso(ends), info["id"], ends.day, _iso(now), business_id),
    )
    queue_billing_email(conn, business_id, "trial_started", info["id"], plan=plan["name"], amount=info["amountCOP"], until=ends)
    return True


def request_preapproval_cancel(conn: sqlite3.Connection, preapproval_id: str | None) -> None:
    """Deja anotado que hay que cancelarla en Mercado Pago; la conciliación reintenta hasta lograrlo."""
    if preapproval_id:
        conn.execute("UPDATE mp_preapprovals SET cancel_requested_at=COALESCE(cancel_requested_at,?) WHERE preapproval_id=?", (_iso(_now()), preapproval_id))


def _link(conn: sqlite3.Connection, business_id: str, preapproval_id: str) -> str | None:
    """Deja esta suscripción como la que renueva el plan. Devuelve la anterior, que hay que cancelar."""
    current = _row(conn, business_id)["mp_preapproval_id"]
    conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=?,cancelled_at=NULL WHERE business_id=?", (preapproval_id, business_id))
    previous = current if current and current != preapproval_id else None
    request_preapproval_cancel(conn, previous)
    return previous


def sync_preapproval(conn: sqlite3.Connection, pre: dict, *, business_hint: str | None = None) -> dict:
    """Guarda/actualiza una suscripción de Mercado Pago ya consultada en su API.

    Debe llamarse dentro de una transacción. Devuelve {"result", "businessId", "previousPreapproval"}.
    El negocio se resuelve, en orden: vínculo existente, external_reference (intento de pago)
    o business_hint (confirmación del propietario con intento vigente, o SUPERADMIN).
    """
    pre_id = mp.valid_id(pre.get("id"))
    existing = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (pre_id,)).fetchone() if pre_id else None
    intent = intent_by_reference(conn, pre.get("external_reference"))
    info = validate_preapproval(pre, existing, intent)
    business_id = existing["business_id"] if existing and existing["business_id"] else None
    if business_id and business_hint and business_hint != business_id:
        raise HTTPException(409, "Esa suscripción de Mercado Pago ya está asociada a otro negocio.")
    if not business_id:
        if intent and intent["plan_id"] == info["planId"]:
            if business_hint and business_hint != intent["business_id"]:
                raise HTTPException(409, "Esa suscripción de Mercado Pago pertenece a otro negocio.")
            business_id = intent["business_id"]
            conn.execute("UPDATE subscription_checkout_intents SET used_at=COALESCE(used_at,?),resolved_at=COALESCE(resolved_at,?) WHERE id=?",
                         (_iso(_now()), _iso(_now()), intent["id"]))
        elif business_hint:
            business_id = business_hint
    now = _iso(_now())
    next_charge = parse_utc(pre.get("next_payment_date"))
    own = bool(existing["created_here"]) if existing else bool(intent and intent["channel"] == "card")
    conn.execute(
        """INSERT INTO mp_preapprovals (preapproval_id,business_id,plan_id,mp_plan_id,payer_key,status,amount_cop,has_trial,created_here,intent_id,next_charge_at,updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(preapproval_id) DO UPDATE SET business_id=COALESCE(mp_preapprovals.business_id,excluded.business_id),
           plan_id=excluded.plan_id,mp_plan_id=excluded.mp_plan_id,payer_key=excluded.payer_key,status=excluded.status,
           amount_cop=excluded.amount_cop,has_trial=excluded.has_trial,intent_id=COALESCE(mp_preapprovals.intent_id,excluded.intent_id),next_charge_at=excluded.next_charge_at,updated_at=excluded.updated_at""",
        (info["id"], business_id, info["planId"], info["mpPlanId"], info["payerKey"], info["status"], info["amountCOP"], int(info["hasTrial"]), int(own),
         intent["id"] if intent and intent["business_id"] == business_id else None, _iso(next_charge.astimezone(timezone.utc)) if next_charge else None, now),
    )
    outcome = {"businessId": business_id, "previousPreapproval": None, "planId": info["planId"]}
    if not business_id:
        return {**outcome, "result": "unlinked"}

    row = _row(conn, business_id)
    if info["status"] == "authorized":
        if existing and existing["cancel_requested_at"]:
            return {**outcome, "result": "cancel_pending"}
        if row["mp_preapproval_id"] == info["id"] and plan_in_force(row) == info["planId"]:
            return {**outcome, "result": "already_linked"}
        previous = row["mp_preapproval_id"] if row["mp_preapproval_id"] != info["id"] else None
        if _grant_trial(conn, business_id, info):
            request_preapproval_cancel(conn, previous)
            return {**outcome, "result": "trial_started", "previousPreapproval": previous}
        if info["hasTrial"] and own:
            # Esa cuenta ya usó la prueba: no puede quedar viva una suscripción con 30 días sin cobro.
            request_preapproval_cancel(conn, info["id"])
            return {**outcome, "result": "trial_refused"}
        if existing and existing["deferred"] and plan_in_force(row) == info["planId"]:
            # Ya tiene este plan pagado: la tarjeta empieza a cobrar cuando termine ese periodo.
            previous = _link(conn, business_id, info["id"])
            conn.execute("UPDATE business_subscriptions SET status='active',pending_plan_id=NULL,payment_failed_at=NULL,updated_at=? WHERE business_id=?", (now, business_id))
            return {**outcome, "result": "renewal_scheduled", "previousPreapproval": previous}
        # Sin prueba: el plan se activa con el primer cobro aprobado (sync_authorized_payment).
        if plan_in_force(row) != info["planId"]:
            conn.execute("UPDATE business_subscriptions SET status='pending_payment',pending_plan_id=?,updated_at=? WHERE business_id=?",
                         (info["planId"], now, business_id))
        return {**outcome, "result": "awaiting_payment"}
    if info["status"] in {"cancelled", "paused"} and row["mp_preapproval_id"] == info["id"]:
        # Se respeta el periodo ya pagado; al vencer, el negocio queda sin plan.
        conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=NULL,cancelled_at=COALESCE(cancelled_at,?),updated_at=? WHERE business_id=?", (now, now, business_id))
        return {**outcome, "result": f"preapproval_{info['status']}"}
    return {**outcome, "result": f"status_{info['status'] or 'unknown'}"}


# --- Pagos --------------------------------------------------------------------------

def payment_reference(payment_id: str) -> str:
    return f"MP-PAY-{payment_id}"


def ticket_url(payment: dict) -> str | None:
    """Página del banco (PSE) o comprobante (Efecty) para terminar el pago."""
    url = payment.get("ticket_url")
    return url if isinstance(url, str) and url.startswith("https://") else None


def _record_payment(conn: sqlite3.Connection, payment: dict, payment_id: str, business_id: str, plan_id: str, preapproval_id: str | None) -> None:
    now = _iso(_now())
    created = parse_utc(payment.get("date_created"))
    conn.execute(
        """INSERT INTO mp_payments (payment_id,business_id,plan_id,preapproval_id,amount_cop,refunded_cop,method,status,status_detail,ticket_url,created_at,updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(payment_id) DO UPDATE SET status=excluded.status,
           status_detail=COALESCE(excluded.status_detail,mp_payments.status_detail),refunded_cop=CASE WHEN excluded.refunded_cop>mp_payments.refunded_cop THEN excluded.refunded_cop ELSE mp_payments.refunded_cop END,
           method=COALESCE(excluded.method,mp_payments.method),ticket_url=COALESCE(excluded.ticket_url,mp_payments.ticket_url),
           preapproval_id=COALESCE(mp_payments.preapproval_id,excluded.preapproval_id),updated_at=excluded.updated_at""",
        (payment_id, business_id, plan_id, preapproval_id, int(round(_amount(payment.get("transaction_amount")) or 0)),
         int(round(_amount(payment.get("transaction_amount_refunded")) or 0)), str(payment["payment_method_id"])[:40] if payment.get("payment_method_id") else None,
         mp.normal_status(payment.get("status")) or "unknown", str(payment["status_detail"])[:80] if payment.get("status_detail") else None,
         ticket_url(payment), _iso(created.astimezone(timezone.utc)) if created else now, now),
    )


def _review(conn: sqlite3.Connection, payment_id: str, note: str) -> None:
    conn.execute("UPDATE mp_payments SET review_note=? WHERE payment_id=?", (note, payment_id))


def _charge_failed(conn: sqlite3.Connection, business_id: str, link: sqlite3.Row, payment_id: str) -> None:
    """Cobro automático rechazado: se avisa al propietario. El plan sigue hasta terminar los días de gracia."""
    paid = conn.execute("SELECT 1 FROM subscription_payments WHERE payment_reference=?", (payment_reference(payment_id),)).fetchone()
    current = _row(conn, business_id)["mp_preapproval_id"]
    # Si falló un cambio de plan, la suscripción vigente sigue bien: no se alarma al cliente por ella.
    if link["cancel_requested_at"] or link["status"] == "cancelled" or paid or (current and current != link["preapproval_id"]):
        return
    # Un aviso atrasado no puede marcar como fallido a quien ya pagó después.
    newer = conn.execute("SELECT 1 FROM mp_payments p JOIN mp_payments f ON f.payment_id=? WHERE p.preapproval_id=? AND p.status='approved' AND p.created_at>f.created_at",
                         (payment_id, link["preapproval_id"])).fetchone()
    if newer:
        return
    conn.execute("UPDATE business_subscriptions SET payment_failed_at=COALESCE(payment_failed_at,?) WHERE business_id=?", (_iso(_now()), business_id))
    queue_billing_email(conn, business_id, "payment_failed", payment_id, plan=SUBSCRIPTION_PLANS[link["plan_id"]]["name"])


def _apply_payment(conn: sqlite3.Connection, payment: dict, payment_id: str, business_id: str, plan_id: str, expected_cop: int, link: sqlite3.Row | None) -> dict:
    """Camino único de todo pago de Mercado Pago, sin importar qué aviso llegó primero."""
    outcome = {"businessId": business_id, "previousPreapproval": None, "planId": plan_id}
    _record_payment(conn, payment, payment_id, business_id, plan_id, link["preapproval_id"] if link else None)
    status = mp.normal_status(payment.get("status"))
    if status in {"refunded", "charged_back"}:
        return {**outcome, **_revoke_payment(conn, business_id, payment_id, status)}
    if status != "approved":
        if status == "rejected" and link:
            _charge_failed(conn, business_id, link, payment_id)
        return {**outcome, "result": f"payment_{status or 'unknown'}"}
    amount = _amount(payment.get("transaction_amount"))
    if str(payment.get("currency_id") or "").upper() != "COP" or amount is None or amount + 0.5 < expected_cop:
        logger.warning("Pago de Mercado Pago con valor o moneda inesperados (negocio %s)", business_id)
        _review(conn, payment_id, "El valor o la moneda no coincide con el plan.")
        return {**outcome, "result": "amount_mismatch"}
    applied = conn.execute("SELECT refunded_at FROM subscription_payments WHERE payment_reference=?", (payment_reference(payment_id),)).fetchone()
    live = bool(link and link["status"] == "authorized" and not link["cancel_requested_at"])
    if applied:
        # El aviso del pago pudo llegar antes que el de la suscripción: falta vincularla para poder cancelarla después.
        latest = last_payment(conn, business_id)
        row = _row(conn, business_id)
        if live and not row["cancelled_at"] and latest and latest["paymentReference"] == payment_reference(payment_id) and plan_in_force(row) == plan_id:
            return {**outcome, "result": "duplicate", "previousPreapproval": _link(conn, business_id, link["preapproval_id"])}
        return {**outcome, "result": "duplicate"}
    if link and link["cancel_requested_at"]:
        charged = parse_utc(payment.get("date_approved") or payment.get("date_created")) or _now()
        if charged > parse_utc(link["cancel_requested_at"]):
            # Cobro de una suscripción que ya mandamos cancelar: no cambia el plan; hay que devolverlo.
            logger.error("Mercado Pago cobró una suscripción cancelada (negocio %s, pago %s)", business_id, payment_id)
            _review(conn, payment_id, "Se cobró después de cancelar la suscripción: corresponde reembolsarlo.")
            return {**outcome, "result": "charged_after_cancel"}
    was_cancelled = _row(conn, business_id)["cancelled_at"]
    apply_verified_payment(conn, business_id, plan_id, payment_reference(payment_id), MP_RECORDED_BY, int(round(amount)))
    previous = None
    if live:
        previous = _link(conn, business_id, link["preapproval_id"])
    elif link:
        # Cobro válido de una suscripción ya cancelada (entró justo antes): suma el mes, pero no se renueva.
        conn.execute("UPDATE business_subscriptions SET cancelled_at=? WHERE business_id=?", (was_cancelled or _iso(_now()), business_id))
    else:
        # Un pago de otro plan reemplaza la suscripción automática anterior (para no cobrar dos veces).
        row = _row(conn, business_id)
        linked = conn.execute("SELECT plan_id FROM mp_preapprovals WHERE preapproval_id=?", (row["mp_preapproval_id"],)).fetchone() if row["mp_preapproval_id"] else None
        if linked and linked["plan_id"] != plan_id:
            previous = row["mp_preapproval_id"]
            request_preapproval_cancel(conn, previous)
            conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=NULL WHERE business_id=?", (business_id,))
    return {**outcome, "result": "payment_applied", "previousPreapproval": previous}


def _revoke_payment(conn: sqlite3.Connection, business_id: str, payment_id: str, status: str) -> dict:
    """Pago reembolsado o con contracargo: se quita el mes que había sumado y se detiene la renovación."""
    if status == "refunded":
        conn.execute("UPDATE mp_payments SET refund_status='done',review_note=NULL WHERE payment_id=?", (payment_id,))
    paid = conn.execute("SELECT * FROM subscription_payments WHERE payment_reference=?", (payment_reference(payment_id),)).fetchone()
    if not paid or paid["refunded_at"]:
        return {"result": f"payment_{status}"}
    now = _now()
    conn.execute("UPDATE subscription_payments SET refunded_at=? WHERE id=?", (_iso(now), paid["id"]))
    subscription_for_business(conn, business_id)  # normaliza vencimientos
    row = _row(conn, business_id)
    previous = None
    expires = parse_utc(row["expires_at"])
    start, end = parse_utc(paid["period_start"]), parse_utc(paid["period_end"])
    # Solo quita tiempo si ese mes es parte de la vigencia actual (no un mes ya usado ni un plan reemplazado).
    counts = bool(end > now and (not row["started_at"] or start >= parse_utc(row["started_at"])))
    if plan_in_force(row) == paid["plan_id"] and expires and (counts or status == "charged_back"):
        new_expiry = max(now, expires - (end - start)) if counts else expires
        previous = row["mp_preapproval_id"]
        request_preapproval_cancel(conn, previous)
        conn.execute("UPDATE business_subscriptions SET expires_at=?,cancelled_at=?,mp_preapproval_id=NULL,payment_failed_at=NULL,updated_at=? WHERE business_id=?",
                     (_iso(new_expiry), _iso(now), _iso(now), business_id))
    queue_billing_email(conn, business_id, status, payment_id, plan=SUBSCRIPTION_PLANS[paid["plan_id"]]["name"], amount=paid["amount_cop"])
    return {"result": f"payment_{status}", "previousPreapproval": previous}


def sync_authorized_payment(conn: sqlite3.Connection, payment: dict) -> dict:
    """Aplica un cobro recurrente ya consultado en la API. Debe llamarse dentro de una transacción."""
    preapproval_id = mp.valid_id(payment.get("preapproval_id"))
    link = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (preapproval_id,)).fetchone() if preapproval_id else None
    if not link or not link["business_id"] or link["plan_id"] not in SUBSCRIPTION_PLANS:
        return {"result": "unlinked_preapproval", "businessId": None, "previousPreapproval": None}
    inner = payment.get("payment") if isinstance(payment.get("payment"), dict) else {}
    payment_id = mp.valid_id(inner.get("id"))
    if not payment_id:  # cobro programado: aún no hay pago
        return {"result": f"payment_{mp.normal_status(inner.get('status')) or 'scheduled'}", "businessId": link["business_id"], "previousPreapproval": None}
    known = conn.execute("SELECT status FROM mp_payments WHERE payment_id=?", (payment_id,)).fetchone()
    if known and known["status"] in {"refunded", "charged_back"}:
        # Este recurso puede seguir diciendo «approved» después de un reembolso.
        return {"result": "duplicate", "businessId": link["business_id"], "previousPreapproval": None}
    charge = {"status": inner.get("status"), "status_detail": inner.get("status_detail"), "transaction_amount": payment.get("transaction_amount"),
              "currency_id": payment.get("currency_id"), "date_created": payment.get("date_created")}
    return _apply_payment(conn, charge, payment_id, link["business_id"], link["plan_id"], _expected_amount(link, link["plan_id"]), link)


def _expected_amount(source: sqlite3.Row, plan_id: str) -> int:
    return source["amount_cop"] or SUBSCRIPTION_PLANS[plan_id]["priceCOP"]


def register_own_preapproval(conn: sqlite3.Connection, preapproval_id: str, business_id: str, plan_id: str, with_trial: bool,
                             intent_id: str | None = None, deferred: bool = False) -> None:
    """Registra una suscripción creada por este backend con el formulario propio (plan y negocio conocidos)."""
    conn.execute(
        "INSERT INTO mp_preapprovals (preapproval_id,business_id,plan_id,has_trial,created_here,status,amount_cop,intent_id,deferred) VALUES (?,?,?,?,1,'created',?,?,?) "
        "ON CONFLICT(preapproval_id) DO UPDATE SET deferred=excluded.deferred",
        (preapproval_id, business_id, plan_id, int(with_trial), SUBSCRIPTION_PLANS[plan_id]["priceCOP"], intent_id, int(deferred)),
    )


def sync_payment(conn: sqlite3.Connection, payment: dict) -> dict:
    """Aplica un pago (PSE, Efecty, tarjeta o cobro de una suscripción) ya consultado en la API. Dentro de una transacción.

    El negocio y el plan salen del intento de pago (external_reference), nunca del navegador. Los cobros
    de una suscripción también llegan como "payment" con la misma referencia MP-PAY-<id>: nunca suman dos meses.
    """
    payment_id = mp.valid_id(payment.get("id"))
    if not payment_id:
        return {"result": "missing_payment_id", "businessId": None, "previousPreapproval": None}
    reference = mp.valid_id(payment.get("external_reference"))
    intent = conn.execute("SELECT * FROM subscription_checkout_intents WHERE id=?", (reference,)).fetchone() if reference and reference.startswith("CHK") else None
    known = conn.execute("SELECT * FROM mp_payments WHERE payment_id=?", (payment_id,)).fetchone()
    if intent and intent["channel"] == "payment" and not mp.is_order(payment_id):
        # Mercado Pago también avisa el pago interno de cada order: contarlo sumaría dos meses.
        return {"result": "order_payment", "businessId": intent["business_id"], "previousPreapproval": None}
    if intent and intent["plan_id"] in SUBSCRIPTION_PLANS:
        link = conn.execute("SELECT * FROM mp_preapprovals WHERE intent_id=? AND business_id=?", (intent["id"], intent["business_id"])).fetchone()
        outcome = _apply_payment(conn, payment, payment_id, intent["business_id"], intent["plan_id"], _expected_amount(link or intent, intent["plan_id"]), link)
        conn.execute("UPDATE subscription_checkout_intents SET resolved_at=COALESCE(resolved_at,?) WHERE id=?", (_iso(_now()), intent["id"]))
        if outcome["result"] == "payment_applied":
            conn.execute("UPDATE subscription_checkout_intents SET used_at=COALESCE(used_at,?) WHERE id=?", (_iso(_now()), intent["id"]))
        return outcome
    if known:  # cobro de suscripción que no trae nuestra referencia (p. ej. su reembolso)
        link = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (known["preapproval_id"],)).fetchone() if known["preapproval_id"] else None
        return _apply_payment(conn, payment, payment_id, known["business_id"], known["plan_id"], known["amount_cop"], link)
    old = conn.execute("SELECT * FROM subscription_payments WHERE payment_reference=?", (payment_reference(payment_id),)).fetchone()
    if old:  # cobro anterior a la tabla mp_payments
        return _apply_payment(conn, payment, payment_id, old["business_id"], old["plan_id"], old["amount_cop"], None)
    return {"result": "unlinked_payment", "businessId": None, "previousPreapproval": None}


def cancel_previous_preapproval(business_id: str, preapproval_id: str | None) -> bool:
    """Cancela en Mercado Pago una suscripción que ya no debe cobrar.

    Se llama FUERA de la transacción. Si falla, queda anotada y la conciliación la reintenta.
    """
    if not preapproval_id or not mp.is_configured():
        return False
    try:
        mp.cancel_preapproval(preapproval_id)
        done = True
    except mp.MercadoPagoError:
        logger.warning("No se pudo cancelar la suscripción %s del negocio %s; se reintentará.", preapproval_id, business_id)
        done = False
    with connection() as conn:
        request_preapproval_cancel(conn, preapproval_id)
        if done:
            conn.execute("UPDATE mp_preapprovals SET status='cancelled',updated_at=? WHERE preapproval_id=?", (_iso(_now()), preapproval_id))
            conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=NULL,cancelled_at=COALESCE(cancelled_at,?) WHERE business_id=? AND mp_preapproval_id=?",
                         (_iso(_now()), business_id, preapproval_id))
    return done
