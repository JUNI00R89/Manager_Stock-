from __future__ import annotations

import logging
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from backend.core.config import NO_PLAN, NO_PLAN_ID, SUBSCRIPTION_PLANS
from backend.core.db import timestamp_iso
from backend.core.plans import PLAN_IN_FORCE_STATES, effective_plan_id, parse_utc, plan_record
from backend.services import mercadopago as mp

logger = logging.getLogger("manager_stock.subscriptions")

# Días que suma cada cobro mensual verificado.
BILLING_PERIOD_DAYS = 30
CHECKOUT_INTENT_HOURS = 48
MP_RECORDED_BY = "mercadopago"

__all__ = ["PLAN_IN_FORCE_STATES", "new_intent", "register_own_preapproval", "sync_payment", "BILLING_PERIOD_DAYS", "subscription_for_business", "apply_verified_payment",
           "last_payment", "trial_available", "create_checkout_intent", "sync_preapproval", "sync_authorized_payment"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat(timespec="seconds")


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
    effective = effective_plan_id(row["plan_id"], row["status"], row["expires_at"])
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
    return {
        "businessId": business_id, "plan": plan, "status": row["status"], "pendingPlan": pending,
        "inForce": effective != NO_PLAN_ID, "features": list(plan["features"]),
        "onTrial": on_trial, "trialEndsAt": timestamp_iso(row["trial_ends_at"]) if on_trial else None,
        "trialAvailable": trial_available(conn, business_id),
        "mercadoPagoLinked": bool(row["mp_preapproval_id"]),
        "startedAt": timestamp_iso(row["started_at"]), "expiresAt": timestamp_iso(row["expires_at"]) if row["expires_at"] else None,
        "updatedAt": timestamp_iso(row["updated_at"]),
    }


def last_payment(conn: sqlite3.Connection, business_id: str) -> dict | None:
    row = conn.execute(
        "SELECT plan_id,amount_cop,payment_reference,period_start,period_end,created_at FROM subscription_payments WHERE business_id=? ORDER BY created_at DESC, rowid DESC LIMIT 1",
        (business_id,),
    ).fetchone()
    if not row:
        return None
    return {"planId": row["plan_id"], "amountCOP": row["amount_cop"], "paymentReference": row["payment_reference"],
            "periodStart": timestamp_iso(row["period_start"]), "periodEnd": timestamp_iso(row["period_end"]), "createdAt": timestamp_iso(row["created_at"])}


def apply_verified_payment(conn: sqlite3.Connection, business_id: str, plan_id: str, payment_reference: str, recorded_by: str | None,
                           amount_cop: int | None = None) -> dict:
    """Registra un cobro verificado y extiende la vigencia. Debe llamarse dentro de una transacción.

    Si el negocio ya tiene ese mismo plan vigente, el nuevo periodo empieza cuando vence
    el actual (pagar antes de tiempo, o al terminar la prueba, no hace perder días). Si es
    otro plan o no hay vigencia, empieza ahora.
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
    same_plan_in_force = (row["plan_id"] == plan_id and row["status"] in PLAN_IN_FORCE_STATES
                          and current_expiry is not None and current_expiry > now)
    period_start = current_expiry if same_plan_in_force else now
    period_end = period_start + timedelta(days=BILLING_PERIOD_DAYS)
    started_at = row["started_at"] if same_plan_in_force else _iso(now)
    # Si había otra solicitud pendiente distinta a este plan, se conserva.
    keep_pending = row["pending_plan_id"] if row["pending_plan_id"] and row["pending_plan_id"] != plan_id else None

    conn.execute(
        "INSERT INTO subscription_payments (id,business_id,plan_id,amount_cop,payment_reference,period_start,period_end,recorded_by) VALUES (?,?,?,?,?,?,?,?)",
        (f"SPAY-{uuid.uuid4().hex[:12].upper()}", business_id, plan_id, amount_cop if amount_cop is not None else plan["priceCOP"], reference,
         _iso(period_start), _iso(period_end), recorded_by),
    )
    conn.execute(
        "UPDATE business_subscriptions SET plan_id=?,status=?,pending_plan_id=?,started_at=?,expires_at=?,trial_ends_at=NULL,updated_at=? WHERE business_id=?",
        (plan_id, "pending_payment" if keep_pending else "active", keep_pending, started_at, _iso(period_end), _iso(now), business_id),
    )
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


def new_intent(conn: sqlite3.Connection, business_id: str, plan_id: str, with_trial: bool, created_by: str | None) -> str:
    """Intento de pago: su id aleatorio viaja como external_reference y liga el pago a este negocio y plan."""
    intent_id = "CHK" + secrets.token_hex(16)
    now = _now()
    conn.execute(
        "INSERT INTO subscription_checkout_intents (id,business_id,plan_id,with_trial,created_by,created_at,expires_at) VALUES (?,?,?,?,?,?,?)",
        (intent_id, business_id, plan_id, int(with_trial), created_by, _iso(now), _iso(now + timedelta(hours=CHECKOUT_INTENT_HOURS))),
    )
    return intent_id


def open_intent(conn: sqlite3.Connection, business_id: str, plan_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM subscription_checkout_intents WHERE business_id=? AND plan_id=? AND expires_at>? ORDER BY created_at DESC LIMIT 1",
        (business_id, plan_id, _iso(_now())),
    ).fetchone()


def _intent_by_reference(conn: sqlite3.Connection, reference: object) -> sqlite3.Row | None:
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


def validate_preapproval(pre: dict, known: sqlite3.Row | None = None) -> dict:
    """Comprueba que la suscripción consultada a Mercado Pago coincide con un plan nuestro.

    `known` es la fila de mp_preapprovals cuando la suscripción la creó este backend (formulario
    propio): el plan y la prueba se toman de ahí, no de lo que diga la suscripción.
    """
    mapped = mp.plan_for_mp_plan(pre.get("preapproval_plan_id"))
    if not mapped and known is not None and known["plan_id"] in SUBSCRIPTION_PLANS and known["created_here"]:
        mapped = (known["plan_id"], bool(known["has_trial"]))
    if not mapped:
        raise HTTPException(422, "La suscripción de Mercado Pago no corresponde a ningún plan configurado de Manager Stock.")
    plan_id, link_with_trial = mapped
    plan = SUBSCRIPTION_PLANS[plan_id]
    recurring = pre.get("auto_recurring") if isinstance(pre.get("auto_recurring"), dict) else {}
    amount = _amount(recurring.get("transaction_amount"))
    currency = str(recurring.get("currency_id") or "").upper()
    if currency != "COP" or amount is None or abs(amount - plan["priceCOP"]) > 0.5:
        raise HTTPException(422, "El valor o la moneda de la suscripción de Mercado Pago no coincide con el plan.")
    has_trial = bool(recurring.get("free_trial")) or link_with_trial
    payer = mp.payer_key(pre.get("payer_id"))
    return {"id": str(pre["id"]), "planId": plan_id, "mpPlanId": str(pre.get("preapproval_plan_id")), "status": str(pre.get("status") or ""),
            "amountCOP": int(round(amount)), "hasTrial": has_trial, "payerKey": payer, "externalReference": pre.get("external_reference")}


def _grant_trial(conn: sqlite3.Connection, business_id: str, info: dict) -> bool:
    plan = SUBSCRIPTION_PLANS[info["planId"]]
    if not plan["trialDays"] or not info["hasTrial"] or not trial_available(conn, business_id):
        return False
    if info["payerKey"] and conn.execute("SELECT 1 FROM subscription_trials WHERE payer_key=?", (info["payerKey"],)).fetchone():
        return False  # esa cuenta de Mercado Pago ya usó la prueba en otro negocio
    row = _row(conn, business_id)
    if effective_plan_id(row["plan_id"], row["status"], row["expires_at"]) != NO_PLAN_ID:
        return False  # la prueba es para quien no tiene plan; con plan vigente se espera el cobro
    now = _now()
    ends = now + timedelta(days=plan["trialDays"])
    conn.execute("INSERT INTO subscription_trials (business_id,payer_key,preapproval_id,plan_id,granted_at,ends_at) VALUES (?,?,?,?,?,?)",
                 (business_id, info["payerKey"], info["id"], info["planId"], _iso(now), _iso(ends)))
    conn.execute(
        "UPDATE business_subscriptions SET plan_id=?,status='active',pending_plan_id=NULL,started_at=?,expires_at=?,trial_ends_at=?,mp_preapproval_id=?,updated_at=? WHERE business_id=?",
        (info["planId"], _iso(now), _iso(ends), _iso(ends), info["id"], _iso(now), business_id),
    )
    return True


def sync_preapproval(conn: sqlite3.Connection, pre: dict, *, business_hint: str | None = None) -> dict:
    """Guarda/actualiza una suscripción de Mercado Pago ya consultada en su API.

    Debe llamarse dentro de una transacción. Devuelve {"result", "businessId", "previousPreapproval"}.
    El negocio se resuelve, en orden: vínculo existente, external_reference (intento de pago)
    o business_hint (confirmación del propietario con intento vigente, o SUPERADMIN).
    """
    pre_id = mp.valid_id(pre.get("id"))
    existing = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (pre_id,)).fetchone() if pre_id else None
    info = validate_preapproval(pre, existing)
    business_id = existing["business_id"] if existing and existing["business_id"] else None
    if business_id and business_hint and business_hint != business_id:
        raise HTTPException(409, "Esa suscripción de Mercado Pago ya está asociada a otro negocio.")
    if not business_id:
        intent = _intent_by_reference(conn, info["externalReference"])
        if intent and intent["plan_id"] == info["planId"]:
            if business_hint and business_hint != intent["business_id"]:
                raise HTTPException(409, "Esa suscripción de Mercado Pago pertenece a otro negocio.")
            business_id = intent["business_id"]
            conn.execute("UPDATE subscription_checkout_intents SET used_at=COALESCE(used_at,?) WHERE id=?", (_iso(_now()), intent["id"]))
        elif business_hint:
            business_id = business_hint
    now = _iso(_now())
    conn.execute(
        """INSERT INTO mp_preapprovals (preapproval_id,business_id,plan_id,mp_plan_id,payer_key,status,amount_cop,has_trial,updated_at)
           VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(preapproval_id) DO UPDATE SET business_id=COALESCE(mp_preapprovals.business_id,excluded.business_id),
           plan_id=excluded.plan_id,mp_plan_id=excluded.mp_plan_id,payer_key=excluded.payer_key,status=excluded.status,
           amount_cop=excluded.amount_cop,has_trial=excluded.has_trial,updated_at=excluded.updated_at""",
        (info["id"], business_id, info["planId"], info["mpPlanId"], info["payerKey"], info["status"], info["amountCOP"], int(info["hasTrial"]), now),
    )
    if not business_id:
        return {"result": "unlinked", "businessId": None, "previousPreapproval": None, "planId": info["planId"]}

    row = _row(conn, business_id)
    previous = row["mp_preapproval_id"] if row["mp_preapproval_id"] and row["mp_preapproval_id"] != info["id"] else None
    if info["status"] == "authorized":
        if _grant_trial(conn, business_id, info):
            return {"result": "trial_started", "businessId": business_id, "previousPreapproval": previous, "planId": info["planId"]}
        # Sin prueba: el plan se activa con el primer cobro aprobado (sync_authorized_payment).
        current = effective_plan_id(row["plan_id"], row["status"], row["expires_at"])
        if current != info["planId"]:
            conn.execute("UPDATE business_subscriptions SET status='pending_payment',pending_plan_id=?,updated_at=? WHERE business_id=?",
                         (info["planId"], now, business_id))
        return {"result": "awaiting_payment", "businessId": business_id, "previousPreapproval": None, "planId": info["planId"]}
    if info["status"] in {"cancelled", "paused"} and row["mp_preapproval_id"] == info["id"]:
        # Se respeta el periodo ya pagado; al vencer, el negocio queda sin plan.
        conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=NULL,updated_at=? WHERE business_id=?", (now, business_id))
        return {"result": f"preapproval_{info['status']}", "businessId": business_id, "previousPreapproval": None, "planId": info["planId"]}
    return {"result": f"status_{info['status'] or 'unknown'}", "businessId": business_id, "previousPreapproval": None, "planId": info["planId"]}


def sync_authorized_payment(conn: sqlite3.Connection, payment: dict) -> dict:
    """Aplica un cobro recurrente ya consultado en la API. Debe llamarse dentro de una transacción."""
    preapproval_id = mp.valid_id(payment.get("preapproval_id"))
    link = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (preapproval_id,)).fetchone() if preapproval_id else None
    if not link or not link["business_id"] or link["plan_id"] not in SUBSCRIPTION_PLANS:
        return {"result": "unlinked_preapproval", "businessId": None, "previousPreapproval": None}
    inner = payment.get("payment") if isinstance(payment.get("payment"), dict) else {}
    status = str(inner.get("status") or "").lower()
    if status != "approved":
        return {"result": f"payment_{status or 'unknown'}", "businessId": link["business_id"], "previousPreapproval": None}
    plan = SUBSCRIPTION_PLANS[link["plan_id"]]
    amount = _amount(payment.get("transaction_amount"))
    currency = str(payment.get("currency_id") or "").upper()
    if currency != "COP" or amount is None or amount + 0.5 < plan["priceCOP"]:
        logger.warning("Cobro de Mercado Pago con valor o moneda inesperados en la suscripción %s", preapproval_id)
        return {"result": "amount_mismatch", "businessId": link["business_id"], "previousPreapproval": None}
    payment_id = mp.valid_id(inner.get("id")) or mp.valid_id(payment.get("id"))
    if not payment_id:
        return {"result": "missing_payment_id", "businessId": link["business_id"], "previousPreapproval": None}
    business_id = link["business_id"]
    row = _row(conn, business_id)
    previous = row["mp_preapproval_id"] if row["mp_preapproval_id"] and row["mp_preapproval_id"] != preapproval_id else None
    try:
        apply_verified_payment(conn, business_id, link["plan_id"], f"MP-PAY-{payment_id}", MP_RECORDED_BY, int(round(amount)))
    except HTTPException as exc:
        if exc.status_code == 409:
            return {"result": "duplicate", "businessId": business_id, "previousPreapproval": None}
        raise
    conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=? WHERE business_id=?", (preapproval_id, business_id))
    return {"result": "payment_applied", "businessId": business_id, "previousPreapproval": previous, "planId": link["plan_id"]}


def register_own_preapproval(conn: sqlite3.Connection, preapproval_id: str, business_id: str, plan_id: str, with_trial: bool) -> None:
    """Registra una suscripción creada por este backend con el formulario propio (plan y negocio conocidos)."""
    conn.execute(
        "INSERT INTO mp_preapprovals (preapproval_id,business_id,plan_id,has_trial,created_here,status) VALUES (?,?,?,?,1,'created') "
        "ON CONFLICT(preapproval_id) DO NOTHING",
        (preapproval_id, business_id, plan_id, int(with_trial)),
    )


def sync_payment(conn: sqlite3.Connection, payment: dict) -> dict:
    """Aplica un pago único (PSE, Efecty, tarjeta…) ya consultado en la API. Dentro de una transacción.

    El negocio y el plan salen del intento de pago (external_reference), nunca del navegador.
    Los cobros de una suscripción también llegan como "payment": su referencia MP-PAY-<id> es la
    misma que usa sync_authorized_payment, así que nunca suman dos periodos.
    """
    status = str(payment.get("status") or "").lower()
    reference = mp.valid_id(payment.get("external_reference"))
    intent = conn.execute("SELECT * FROM subscription_checkout_intents WHERE id=?", (reference,)).fetchone() if reference and reference.startswith("CHK") else None
    if not intent or intent["plan_id"] not in SUBSCRIPTION_PLANS:
        return {"result": "unlinked_payment", "businessId": None, "previousPreapproval": None}
    business_id = intent["business_id"]
    if status != "approved":
        return {"result": f"payment_{status or 'unknown'}", "businessId": business_id, "previousPreapproval": None}
    plan = SUBSCRIPTION_PLANS[intent["plan_id"]]
    amount = _amount(payment.get("transaction_amount"))
    currency = str(payment.get("currency_id") or "").upper()
    if currency != "COP" or amount is None or amount + 0.5 < plan["priceCOP"]:
        logger.warning("Pago de Mercado Pago con valor o moneda inesperados (negocio %s)", business_id)
        return {"result": "amount_mismatch", "businessId": business_id, "previousPreapproval": None}
    payment_id = mp.valid_id(payment.get("id"))
    if not payment_id:
        return {"result": "missing_payment_id", "businessId": business_id, "previousPreapproval": None}
    row = _row(conn, business_id)
    # Un pago de otro plan reemplaza la suscripción automática anterior (para no cobrar dos veces).
    previous = row["mp_preapproval_id"] if row["mp_preapproval_id"] and row["plan_id"] != intent["plan_id"] else None
    try:
        apply_verified_payment(conn, business_id, intent["plan_id"], f"MP-PAY-{payment_id}", MP_RECORDED_BY, int(round(amount)))
    except HTTPException as exc:
        if exc.status_code == 409:
            return {"result": "duplicate", "businessId": business_id, "previousPreapproval": None}
        raise
    conn.execute("UPDATE subscription_checkout_intents SET used_at=COALESCE(used_at,?) WHERE id=?", (_iso(_now()), intent["id"]))
    if previous:
        conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=NULL WHERE business_id=?", (business_id,))
    return {"result": "payment_applied", "businessId": business_id, "previousPreapproval": previous, "planId": intent["plan_id"]}


def cancel_previous_preapproval(business_id: str, preapproval_id: str | None) -> bool:
    """Cancela en Mercado Pago la suscripción anterior tras un cambio de plan (para no cobrar dos veces).

    Se llama FUERA de la transacción. Un fallo se registra y no deshace la activación.
    """
    if not preapproval_id or not mp.is_configured():
        return False
    try:
        mp.cancel_preapproval(preapproval_id)
        return True
    except mp.MercadoPagoError:
        logger.warning("No se pudo cancelar la suscripción anterior de Mercado Pago del negocio %s; revisar manualmente.", business_id)
        return False
