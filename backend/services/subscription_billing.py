"""Operaciones de la suscripción que hablan con Mercado Pago: consultar, cancelar, reembolsar y conciliar.

Regla: nunca se llama a Mercado Pago con una transacción abierta. Primero se consulta, luego se guarda.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException

from backend.core.config import NO_PLAN_ID, SUBSCRIPTION_PLANS
from backend.core.db import connection, timestamp_iso
from backend.core.plans import GRACE_DAYS, parse_utc
from backend.services import mercadopago as mp
from backend.services.billing_emails import queue_billing_email, send_pending_emails
from backend.services.subscriptions import (
    cancel_previous_preapproval,
    payment_reference,
    plan_in_force,
    subscription_for_business,
    sync_authorized_payment,
    sync_payment,
    sync_preapproval,
)

logger = logging.getLogger("manager_stock.subscriptions")

PENDING_STATES = ("pending", "in_process", "authorized", "in_mediation")
# Mercado Pago hace el primer cobro de una suscripción en más o menos una hora.
FIRST_CHARGE_HOURS = 2
IN_FLIGHT_MINUTES = 3
BATCH = 40
MP_UNAVAILABLE = "No fue posible comunicarse con Mercado Pago. Intenta de nuevo en unos minutos."


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat(timespec="seconds")


def in_transaction(work):
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            result = work(conn)
            conn.commit()
            return result
        except BaseException:
            conn.rollback()
            raise


def finish(outcome: dict) -> dict:
    """Después de guardar: cancela en Mercado Pago la suscripción que quedó reemplazada."""
    if outcome.get("previousPreapproval"):
        cancel_previous_preapproval(outcome["businessId"], outcome["previousPreapproval"])
    return outcome


# --- Consultar en Mercado Pago ---------------------------------------------------------

def refresh_preapproval(preapproval_id: str) -> list[dict]:
    """Vuelve a leer la suscripción y sus cobros. Devuelve los cobros leídos."""
    pre = mp.get_preapproval(preapproval_id)
    charges = mp.search_authorized_payments(preapproval_id)
    finish(in_transaction(lambda conn: sync_preapproval(conn, pre)))
    for charge in sorted(charges, key=lambda c: str(c.get("date_created") or "")):
        finish(in_transaction(lambda conn, c=charge: sync_authorized_payment(conn, c)))
    return charges


def refresh_payment(payment_id: str) -> dict:
    payment = mp.get_payment(payment_id)
    outcome = finish(in_transaction(lambda conn: sync_payment(conn, payment)))
    if outcome["result"] == "order_payment":  # aviso del pago interno de una order: manda el estado de la order
        for order in mp.search_orders(payment["external_reference"]):
            outcome = finish(in_transaction(lambda conn, o=order: sync_payment(conn, o)))
    return outcome


def refresh_business(business_id: str) -> None:
    """Pone al día un negocio sin esperar los avisos de Mercado Pago (p. ej. al volver del banco)."""
    with connection() as conn:
        pres = [r["preapproval_id"] for r in _live_preapprovals(conn, business_id)]
        payments = [r["payment_id"] for r in _pending_payments(conn, business_id)]
        intents = _lost_intents(conn, business_id)
    for payment_id in payments[:5]:
        refresh_payment(payment_id)
    for intent_id in intents:
        refresh_intent(intent_id)
    for preapproval_id in pres[:5]:
        refresh_preapproval(preapproval_id)


def refresh_intent(intent_id: str) -> None:
    """Busca lo que quedó de un intento cuya respuesta se perdió (se cortó la conexión al pagar)."""
    for pre in mp.search_preapprovals(intent_id):
        finish(in_transaction(lambda conn, p=pre: sync_preapproval(conn, p)))
    for payment in mp.search_orders(intent_id) + mp.search_payments(intent_id):
        finish(in_transaction(lambda conn, p=payment: sync_payment(conn, p)))


def _live_preapprovals(conn: sqlite3.Connection, business_id: str) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM mp_preapprovals WHERE business_id=? AND COALESCE(status,'')<>'cancelled' ORDER BY created_at", (business_id,)).fetchall()


def _lost_intents(conn: sqlite3.Connection, business_id: str) -> list[str]:
    return [r["id"] for r in conn.execute(
        "SELECT id FROM subscription_checkout_intents WHERE business_id=? AND channel<>'link' AND resolved_at IS NULL AND created_at>? ORDER BY created_at DESC LIMIT 5",
        (business_id, _iso(_now() - timedelta(days=2)))).fetchall()]


def _pending_payments(conn: sqlite3.Connection, business_id: str) -> list[sqlite3.Row]:
    marks = ",".join("?" * len(PENDING_STATES))
    return conn.execute(f"SELECT * FROM mp_payments WHERE business_id=? AND status IN ({marks}) ORDER BY created_at DESC", (business_id, *PENDING_STATES)).fetchall()


# --- Antes de iniciar un cobro ---------------------------------------------------------

def _linked_in_force(conn: sqlite3.Connection, business_id: str) -> str | None:
    subscription_for_business(conn, business_id)
    row = conn.execute("SELECT * FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
    return row["mp_preapproval_id"] if plan_in_force(row) != NO_PLAN_ID else None


def clear_unfinished_checkouts(business_id: str, plan_id: str) -> None:
    """Evita cobrar dos veces: resuelve cualquier suscripción o comprobante que siga vivo antes de abrir otro."""
    with connection() as conn:
        lost = _lost_intents(conn, business_id)
    try:
        for intent_id in lost:
            refresh_intent(intent_id)
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, MP_UNAVAILABLE) from exc
    with connection() as conn:
        keep = _linked_in_force(conn, business_id)
        unfinished = [r for r in _live_preapprovals(conn, business_id) if r["preapproval_id"] != keep]
        stale_tickets = [r["payment_id"] for r in _pending_payments(conn, business_id)
                         if r["plan_id"] != plan_id and not r["preapproval_id"] and r["status"] == "pending"]
    for old in unfinished:
        pre_id = old["preapproval_id"]
        try:
            charges = refresh_preapproval(pre_id)
        except mp.MercadoPagoError as exc:
            raise HTTPException(502, MP_UNAVAILABLE) from exc
        with connection() as conn:
            fresh = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (pre_id,)).fetchone()
            linked = _linked_in_force(conn, business_id)
        if fresh["status"] == "cancelled" or linked == pre_id:
            continue  # ya se cobró y quedó activa, o ya no existe
        states = {mp.normal_status((c.get("payment") or {}).get("status")) for c in charges if isinstance(c.get("payment"), dict)}
        created = parse_utc(old["created_at"]) or _now()
        waiting = fresh["status"] == "authorized" and not fresh["cancel_requested_at"] and "rejected" not in states
        if states & set(PENDING_STATES) or (waiting and created > _now() - timedelta(hours=FIRST_CHARGE_HOURS)):
            raise HTTPException(409, "Mercado Pago todavía está confirmando tu pago anterior. Espera unos minutos o cancela esa solicitud antes de pagar de nuevo.")
        if not cancel_previous_preapproval(business_id, pre_id):
            raise HTTPException(502, MP_UNAVAILABLE)
    for payment_id in stale_tickets:
        _cancel_ticket(payment_id)


def ensure_nothing_in_flight(conn: sqlite3.Connection, business_id: str, seen: int | None = None) -> int:
    """Un doble clic no abre dos cobros. Devuelve cuántos intentos hay.

    Se llama al empezar y otra vez dentro de la transacción que crea el intento, con `seen`: si en
    medio apareció otro intento (aunque ya haya terminado), esta petición es el segundo clic.
    """
    since = _iso(_now() - timedelta(minutes=IN_FLIGHT_MINUTES))
    if conn.execute("SELECT 1 FROM subscription_checkout_intents WHERE business_id=? AND channel<>'link' AND resolved_at IS NULL AND created_at>?", (business_id, since)).fetchone() \
            or (seen is not None and _count_intents(conn, business_id) != seen):
        raise HTTPException(409, "Ya estamos procesando un pago de tu negocio. Espera unos minutos antes de intentarlo de nuevo.")
    return _count_intents(conn, business_id)


def _count_intents(conn: sqlite3.Connection, business_id: str) -> int:
    return conn.execute("SELECT COUNT(*) FROM subscription_checkout_intents WHERE business_id=?", (business_id,)).fetchone()[0]


def resolve_intent(intent_id: str) -> None:
    with connection() as conn:
        conn.execute("UPDATE subscription_checkout_intents SET resolved_at=COALESCE(resolved_at,?) WHERE id=?", (_iso(_now()), intent_id))


# --- Cancelar ----------------------------------------------------------------------------

def _cancel_ticket(payment_id: str) -> bool:
    """Anula un pago pendiente. Si ya se pagó mientras tanto, se aplica en vez de perderse."""
    try:
        try:
            mp.cancel_payment(payment_id)
        except mp.MercadoPagoRejected:
            pass  # el medio no permite anular o ya cambió de estado: manda lo que diga Mercado Pago
        return refresh_payment(payment_id)["result"] == "payment_cancelled"
    except mp.MercadoPagoError:
        logger.warning("No se pudo anular el pago pendiente %s", payment_id)
        return False


def cancel_pending_checkout(business_id: str) -> None:
    """Descarta la solicitud sin terminar; el plan vigente no cambia."""
    with connection() as conn:
        keep = _linked_in_force(conn, business_id)
        pres = [r["preapproval_id"] for r in _live_preapprovals(conn, business_id) if r["preapproval_id"] != keep]
        tickets = [r["payment_id"] for r in _pending_payments(conn, business_id) if not r["preapproval_id"]]
    for pre_id in pres:
        if not cancel_previous_preapproval(business_id, pre_id):
            raise HTTPException(502, MP_UNAVAILABLE)
        _safely(refresh_preapproval, pre_id)  # si alcanzó a cobrarse, el mes se aplica
    stuck = [payment_id for payment_id in tickets if not _cancel_ticket(payment_id)]

    def clear(conn):
        conn.execute("UPDATE business_subscriptions SET status=CASE WHEN status='pending_payment' THEN 'active' ELSE status END,pending_plan_id=NULL,"
                     "payment_failed_at=CASE WHEN mp_preapproval_id IS NULL THEN NULL ELSE payment_failed_at END,updated_at=? WHERE business_id=?", (_iso(_now()), business_id))
        return _pending_payments(conn, business_id)

    if in_transaction(clear) and stuck:
        raise HTTPException(409, "Mercado Pago no permite anular ese pago ahora. Si no lo pagas, vence solo; si lo pagas, se aplica a tu plan.")


def cancel_renewal(business_id: str) -> dict:
    """Detiene los cobros automáticos. El negocio conserva lo pagado (o la prueba) hasta el vencimiento."""
    with connection() as conn:
        current = subscription_for_business(conn, business_id)
        row = conn.execute("SELECT mp_preapproval_id FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
        live = [r["preapproval_id"] for r in _live_preapprovals(conn, business_id)]
    if row["mp_preapproval_id"] and row["mp_preapproval_id"] not in live:
        live.append(row["mp_preapproval_id"])
    if not live:
        raise HTTPException(409, "Tu plan no tiene renovación automática: no se te hará ningún cobro.")
    for pre_id in live:
        if not cancel_previous_preapproval(business_id, pre_id):
            raise HTTPException(502, "Mercado Pago no respondió. Seguiremos intentando cancelar los cobros; revisa el estado en unos minutos.")
        _safely(refresh_preapproval, pre_id)  # si alcanzó a cobrarse, el mes se aplica

    def save(conn):
        now = _iso(_now())
        conn.execute("UPDATE business_subscriptions SET mp_preapproval_id=NULL,payment_failed_at=NULL,cancelled_at=?,pending_plan_id=NULL,"
                     "status=CASE WHEN status='pending_payment' THEN 'active' ELSE status END,updated_at=? WHERE business_id=?", (now, now, business_id))
        if current["inForce"] and current["expiresAt"]:
            queue_billing_email(conn, business_id, "cancelled", live[-1], plan=current["plan"]["name"], until=parse_utc(current["expiresAt"]))
        return subscription_for_business(conn, business_id)

    return in_transaction(save)


# --- Historial y reembolsos ------------------------------------------------------------

def payment_out(row: sqlite3.Row) -> dict:
    return {"paymentId": row["payment_id"], "planId": row["plan_id"], "planName": SUBSCRIPTION_PLANS.get(row["plan_id"], {}).get("name", row["plan_id"]),
            "amountCOP": row["amount_cop"], "refundedCOP": row["refunded_cop"], "method": row["method"], "status": row["status"],
            "automatic": bool(row["preapproval_id"]), "ticketUrl": row["ticket_url"] if row["status"] == "pending" else None,
            "refundReason": row["refund_reason"], "refundStatus": row["refund_status"],
            "createdAt": timestamp_iso(row["created_at"]), "periodStart": timestamp_iso(row["period_start"]), "periodEnd": timestamp_iso(row["period_end"])}


# También salen los pagos anteriores a mp_payments y los que registró SUPERADMIN a mano (sin paymentId reembolsable).
HISTORY = """SELECT m.payment_id,m.plan_id,m.amount_cop,m.refunded_cop,m.method,m.status,m.preapproval_id,m.ticket_url,m.refund_reason,
    m.refund_status,m.review_note,m.business_id,m.created_at,s.period_start,s.period_end
    FROM mp_payments m LEFT JOIN subscription_payments s ON s.payment_reference='MP-PAY-' || m.payment_id"""


def payment_history(conn: sqlite3.Connection, business_id: str) -> list[dict]:
    items = [payment_out(r) for r in conn.execute(HISTORY + " WHERE m.business_id=? ORDER BY m.created_at DESC LIMIT 60", (business_id,)).fetchall()]
    known = {payment_reference(i["paymentId"]) for i in items}
    for row in conn.execute("SELECT * FROM subscription_payments WHERE business_id=? ORDER BY created_at DESC LIMIT 60", (business_id,)).fetchall():
        if row["payment_reference"] in known:
            continue
        from_mp = row["payment_reference"].startswith("MP-PAY-") and row["recorded_by"] == "mercadopago"
        items.append({"paymentId": row["payment_reference"][7:] if from_mp else None, "planId": row["plan_id"], "planName": SUBSCRIPTION_PLANS.get(row["plan_id"], {}).get("name", row["plan_id"]),
                      "amountCOP": row["amount_cop"], "refundedCOP": 0, "method": None if from_mp else "manual", "status": "refunded" if row["refunded_at"] else "approved",
                      "automatic": False, "ticketUrl": None, "refundReason": None, "refundStatus": None,
                      "createdAt": timestamp_iso(row["created_at"]), "periodStart": timestamp_iso(row["period_start"]), "periodEnd": timestamp_iso(row["period_end"])})
    return sorted(items, key=lambda i: i["createdAt"] or "", reverse=True)[:60]


def _business_payment(business_id: str, payment_id: str) -> sqlite3.Row:
    """El pago, solo si es de este negocio. Los anteriores a mp_payments se traen de Mercado Pago."""
    with connection() as conn:
        row = conn.execute("SELECT * FROM mp_payments WHERE payment_id=? AND business_id=?", (payment_id, business_id)).fetchone()
        old = None if row else conn.execute("SELECT 1 FROM subscription_payments WHERE payment_reference=? AND business_id=? AND recorded_by='mercadopago'",
                                            (payment_reference(payment_id), business_id)).fetchone()
    if row:
        return row
    if not old:
        raise HTTPException(404, "Pago no encontrado.")
    try:
        refresh_payment(payment_id)
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, MP_UNAVAILABLE) from exc
    with connection() as conn:
        return conn.execute("SELECT * FROM mp_payments WHERE payment_id=? AND business_id=?", (payment_id, business_id)).fetchone()


def request_refund(business_id: str, payment_id: str, reason: str) -> None:
    payment = _business_payment(business_id, payment_id)
    if payment["status"] != "approved":
        raise HTTPException(409, "Solo se puede pedir el reembolso de un pago aprobado.")
    if payment["refund_status"] in {"requested", "processing"}:
        raise HTTPException(409, "Ya pediste el reembolso de este pago. Te avisaremos cuando lo revisemos.")
    if payment["refund_status"] == "declined":
        raise HTTPException(409, "Ya revisamos esa solicitud. Escríbenos desde Soporte si necesitas más información.")
    with connection() as conn:
        conn.execute("UPDATE mp_payments SET refund_status='requested',refund_requested_at=?,refund_reason=? WHERE payment_id=?", (_iso(_now()), reason, payment_id))


def decline_refund(business_id: str, payment_id: str) -> None:
    if _business_payment(business_id, payment_id)["refund_status"] != "requested":
        raise HTTPException(409, "Este pago no tiene una solicitud de reembolso pendiente.")
    with connection() as conn:
        conn.execute("UPDATE mp_payments SET refund_status='declined' WHERE payment_id=? AND refund_status='requested'", (payment_id,))


def refund(business_id: str, payment_id: str) -> str:
    """Devuelve todo el pago. El mes se quita solo cuando Mercado Pago confirma el reembolso."""
    payment = _business_payment(business_id, payment_id)
    if payment["status"] != "approved":
        raise HTTPException(409, "Solo se puede reembolsar un pago aprobado.")
    try:
        # La llave cambia cada día: un doble clic no repite el reembolso y un fallo se puede reintentar mañana.
        mp.refund_payment(payment_id, idempotency_key=f"refund-{payment_id}-{_now():%Y%m%d}")
    except mp.MercadoPagoRejected as exc:
        if exc.status_code in {401, 403}:
            raise HTTPException(503, "Mercado Pago no autorizó el reembolso con estas credenciales. Revísalas en la configuración del servidor.") from exc
        raise HTTPException(422, "Mercado Pago no permitió el reembolso. Revisa el saldo de la cuenta, la antigüedad del pago (máximo 180 días) o hazlo desde su panel.") from exc
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, "Mercado Pago no confirmó el reembolso. Actualiza en unos minutos antes de repetirlo.") from exc
    with connection() as conn:
        conn.execute("UPDATE mp_payments SET refund_status='processing' WHERE payment_id=?", (payment_id,))
    try:
        result = refresh_payment(payment_id)["result"]
    except mp.MercadoPagoError:
        result = ""
    return "refunded" if result == "payment_refunded" else "processing"


def payments_to_review(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(HISTORY.replace("SELECT m.", "SELECT b.name AS business_name,m.", 1).replace("LEFT JOIN", "JOIN businesses b ON b.id=m.business_id LEFT JOIN", 1)
                        + " WHERE m.refund_status='requested' OR m.review_note IS NOT NULL ORDER BY m.updated_at DESC LIMIT 100").fetchall()
    return [{**payment_out(r), "businessId": r["business_id"], "businessName": r["business_name"], "reviewNote": r["review_note"]} for r in rows]


# --- Conciliación periódica ------------------------------------------------------------

def reconcile_subscriptions() -> None:
    """Red de seguridad por si se pierde un aviso: reintenta cancelaciones y revisa cobros por vencer o pendientes."""
    if mp.is_configured():
        now = _now()
        soon, old = _iso(now + timedelta(days=1)), _iso(now - timedelta(days=GRACE_DAYS + 10))
        marks = ",".join("?" * len(PENDING_STATES))
        with connection() as conn:
            to_cancel = conn.execute("SELECT preapproval_id,business_id FROM mp_preapprovals WHERE cancel_requested_at IS NOT NULL AND COALESCE(status,'')<>'cancelled' "
                                     "ORDER BY COALESCE(checked_at,'') LIMIT ?", (BATCH,)).fetchall()
            # Por cobrarse o vencidas hace poco, más las que esperan su primer cobro.
            to_check = conn.execute(
                "SELECT p.preapproval_id FROM mp_preapprovals p JOIN business_subscriptions b ON b.business_id=p.business_id WHERE p.cancel_requested_at IS NULL "
                "AND COALESCE(p.status,'')<>'cancelled' AND ((b.mp_preapproval_id=p.preapproval_id AND (b.expires_at IS NULL OR p.next_charge_at<? OR (b.expires_at<? AND b.expires_at>?))) "
                "OR COALESCE(b.mp_preapproval_id,'')<>p.preapproval_id) ORDER BY COALESCE(p.checked_at,'') LIMIT ?", (_iso(now), soon, old, BATCH)).fetchall()
            payments = conn.execute(f"SELECT payment_id FROM mp_payments WHERE (status IN ({marks}) OR refund_status='processing') AND created_at>? "
                                    "ORDER BY COALESCE(checked_at,'') LIMIT ?", (*PENDING_STATES, _iso(now - timedelta(days=200)), BATCH)).fetchall()
            # Canceladas hace poco: pudieron cobrarse segundos antes de cancelar.
            to_check += conn.execute("SELECT preapproval_id FROM mp_preapprovals WHERE status='cancelled' AND business_id IS NOT NULL AND created_at>? "
                                     "ORDER BY COALESCE(checked_at,'') LIMIT ?", ((now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"), BATCH)).fetchall()
            intents = conn.execute("SELECT id FROM subscription_checkout_intents WHERE channel<>'link' AND resolved_at IS NULL AND created_at>? AND created_at<? LIMIT ?",
                                   (_iso(now - timedelta(days=2)), _iso(now - timedelta(minutes=IN_FLIGHT_MINUTES)), BATCH)).fetchall()
        for row in to_cancel:
            _checked("mp_preapprovals", "preapproval_id", row["preapproval_id"])
            cancel_previous_preapproval(row["business_id"], row["preapproval_id"])
        for row in to_check:
            _checked("mp_preapprovals", "preapproval_id", row["preapproval_id"])
            _safely(refresh_preapproval, row["preapproval_id"])
        for row in payments:
            _checked("mp_payments", "payment_id", row["payment_id"])
            _safely(refresh_payment, row["payment_id"])
        for row in intents:
            _safely(refresh_intent, row["id"])
    queue_reminders()
    send_pending_emails()


def _checked(table: str, key: str, value: str) -> None:
    with connection() as conn:
        conn.execute(f"UPDATE {table} SET checked_at=? WHERE {key}=?", (_now().isoformat(), value))


def _safely(work, value: str) -> None:
    try:
        work(value)
    except (mp.MercadoPagoError, HTTPException) as exc:
        logger.warning("No se pudo conciliar %s: %s", value, exc.__class__.__name__)


def queue_reminders() -> None:
    """Avisa 3 días antes del fin de la prueba o del vencimiento de un plan que no se renueva solo."""
    now = _now()
    with connection() as conn:
        rows = conn.execute("SELECT * FROM business_subscriptions WHERE plan_id<>? AND status IN ('active','pending_payment') AND cancelled_at IS NULL AND expires_at>? AND expires_at<?",
                            (NO_PLAN_ID, _iso(now), _iso(now + timedelta(days=3)))).fetchall()
        for row in rows:
            plan = SUBSCRIPTION_PLANS.get(row["plan_id"])
            kind = "trial_ending" if row["trial_ends_at"] and row["mp_preapproval_id"] else "expiring" if not row["mp_preapproval_id"] else None
            if plan and kind:
                queue_billing_email(conn, row["business_id"], kind, row["expires_at"], plan=plan["name"], amount=plan["priceCOP"], until=parse_utc(row["expires_at"]))
