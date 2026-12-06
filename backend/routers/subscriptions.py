from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.core import config
from backend.core.config import SUBSCRIPTION_PLANS
from backend.core.context import current_business_id, current_identity
from backend.core.db import audit, connection
from backend.core.plans import FEATURE_LABELS, PLAN_IN_FORCE_STATES, parse_utc
from backend.core.rate_limit import SlidingWindowLimiter, client_ip, too_many_attempts
from backend.services import mercadopago as mp
from backend.services import subscription_billing as billing
from backend.services.subscriptions import (
    apply_verified_payment,
    cancel_previous_preapproval,
    create_checkout_intent,
    last_payment,
    open_intent,
    subscription_for_business,
    sync_authorized_payment,
    new_intent,
    register_own_preapproval,
    sync_payment,
    sync_preapproval,
    trial_available,
    intent_by_reference,
    ticket_url,
    validate_preapproval,
)

logger = logging.getLogger("manager_stock.subscriptions")
router = APIRouter()

# Límites anti-abuso: confirmar un retorno consulta la API de Mercado Pago.
confirmations_by_business = SlidingWindowLimiter(10, 3600)
webhooks_by_ip = SlidingWindowLimiter(120, 60)
MAX_WEBHOOK_BODY_BYTES = 16 * 1024


def _public_plan(plan: dict) -> dict:
    return {**plan, "featureLabels": [FEATURE_LABELS[f] for f in plan["features"] if f in FEATURE_LABELS]}


@router.get("/api/subscription/plans")
def list_subscription_plans():
    # Los links de pago ya no son públicos: cada pago se inicia con un intento ligado al negocio.
    return [{**_public_plan(plan), "checkoutAvailable": bool(mp.configured_link(plan["id"]) or (plan["id"] == "entrepreneur" and mp.configured_link("entrepreneur_no_trial")))}
            for plan in SUBSCRIPTION_PLANS.values()]


def _require_owner() -> dict:
    identity = current_identity()
    if identity["role"] != "owner":
        raise HTTPException(403, "Solo el propietario puede gestionar la suscripción.")
    return identity


@router.get("/api/subscription")
def get_business_subscription():
    _require_owner()
    with connection() as conn:
        return subscription_for_business(conn, current_business_id())


@router.get("/api/subscription/features")
def get_subscription_features():
    """Plan vigente y funciones habilitadas; lo consultan todos los roles para mostrar u ocultar módulos."""
    with connection() as conn:
        sub = subscription_for_business(conn, current_business_id())
    return {"planId": sub["plan"]["id"], "planName": sub["plan"]["name"], "inForce": sub["inForce"], "features": sub["features"],
            "onTrial": sub["onTrial"], "trialEndsAt": sub["trialEndsAt"], "expiresAt": sub["expiresAt"], "status": sub["status"], "mercadoPagoLinked": sub["mercadoPagoLinked"],
            "inGrace": sub["inGrace"], "graceEndsAt": sub["graceEndsAt"], "cancelledAt": sub["cancelledAt"], "paymentFailedAt": sub["paymentFailedAt"]}


class SubscriptionSelectionPayload(BaseModel):
    planId: Literal["entrepreneur", "business", "enterprise"]


@router.put("/api/subscription")
def request_subscription_plan(payload: SubscriptionSelectionPayload):
    """Registra la solicitud y devuelve el link de pago de Mercado Pago ligado a este negocio.

    Nunca activa un plan: la activación ocurre solo cuando Mercado Pago confirma la
    suscripción/cobro (webhook o confirmación de retorno verificada en su API) o
    cuando SUPERADMIN registra un pago verificado.
    """
    identity = _require_owner()
    business_id = current_business_id()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    plan = SUBSCRIPTION_PLANS[payload.planId]
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            current = subscription_for_business(conn, business_id)
            if current["inForce"] and current["plan"]["id"] == payload.planId and current["mercadoPagoLinked"]:
                # Evita una segunda suscripción (doble cobro mensual) del mismo plan.
                raise HTTPException(409, f"Tu plan {plan['name']} ya se renueva automáticamente con Mercado Pago.")
            conn.execute("UPDATE business_subscriptions SET status='pending_payment',pending_plan_id=?,updated_at=? WHERE business_id=?",
                         (payload.planId, now, business_id))
            checkout = create_checkout_intent(conn, business_id, payload.planId, identity["id"])
            audit(conn, "subscription_payment_pending", "subscription", business_id,
                  {"requestedPlan": payload.planId, "priceCOP": plan["priceCOP"], "withTrial": bool(checkout and checkout["withTrial"]),
                   "checkout": "mercadopago" if checkout else "manual"})
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        result = subscription_for_business(conn, business_id)
    return {**result, "checkoutUrl": checkout["url"] if checkout else None, "checkoutWithTrial": bool(checkout and checkout["withTrial"])}


class MercadoPagoConfirmationPayload(BaseModel):
    preapprovalId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


@router.post("/api/subscription/mercadopago/confirm")
def confirm_mercadopago_return(payload: MercadoPagoConfirmationPayload):
    """Al volver de Mercado Pago (?preapproval_id=...), verifica la suscripción en la API y la asocia.

    Requisitos: sesión del propietario, un intento de pago vigente del mismo plan para este
    negocio y que la suscripción no pertenezca a otro negocio. El estado se lee de Mercado Pago,
    no del navegador.
    """
    identity = _require_owner()
    business_id = current_business_id()
    wait = confirmations_by_business.acquire(business_id)
    if wait:
        raise too_many_attempts(wait, "Demasiadas confirmaciones de pago seguidas.")
    if not mp.is_configured():
        raise HTTPException(503, "La verificación automática con Mercado Pago no está configurada. El equipo verificará tu pago.")
    try:
        pre = mp.get_preapproval(payload.preapprovalId)
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, "No se pudo verificar la suscripción con Mercado Pago. Intenta de nuevo en unos minutos.") from exc
    payments = _approved_payments(payload.preapprovalId)
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            linked = conn.execute("SELECT * FROM mp_preapprovals WHERE preapproval_id=?", (mp.valid_id(pre.get("id")),)).fetchone()
            info = validate_preapproval(pre, linked, intent_by_reference(conn, pre.get("external_reference")))
            if not (linked and linked["business_id"] == business_id):
                intent = open_intent(conn, business_id, info["planId"])
                if not intent:
                    raise HTTPException(409, "No hay un pago iniciado para ese plan desde este negocio. Pulsa «Pagar» de nuevo.")
                created = parse_utc(pre.get("date_created"))
                intent_at = parse_utc(intent["created_at"])
                # Una suscripción creada antes de pulsar «Pagar» no es de este intento.
                if created and intent_at and created < intent_at - timedelta(minutes=10):
                    raise HTTPException(409, "Esa suscripción de Mercado Pago es anterior a tu solicitud de pago.")
            outcome = sync_preapproval(conn, pre, business_hint=business_id)
            for payment in payments:
                paid = sync_authorized_payment(conn, payment)
                if paid["result"] == "payment_applied":
                    outcome = {**outcome, "result": "payment_applied", "previousPreapproval": paid["previousPreapproval"] or outcome.get("previousPreapproval")}
            audit(conn, "subscription_mercadopago_confirmed", "subscription", business_id,
                  {"preapprovalId": info["id"], "result": outcome["result"], "by": identity["id"]})
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        result = subscription_for_business(conn, business_id)
    if outcome.get("previousPreapproval"):
        cancel_previous_preapproval(business_id, outcome["previousPreapproval"])
    return {**result, "mercadoPagoResult": outcome["result"]}


def _approved_payments(preapproval_id: str) -> list[dict]:
    try:
        return mp.search_authorized_payments(preapproval_id)
    except mp.MercadoPagoError:
        return []  # los cobros también llegan por webhook


EMAIL_PATTERN = r"^[^@\s<>]{1,64}@[^@\s<>]{1,190}\.[A-Za-z]{2,24}$"


def _email_field():
    return Field(min_length=6, max_length=254, pattern=EMAIL_PATTERN)


# --- Pasarela propia (Checkout Bricks) ------------------------------------------------
# La web muestra los formularios seguros de Mercado Pago con el diseño de Manager Stock.
# Los datos de tarjeta van directo del navegador a Mercado Pago (iframes); aquí solo llega
# un token de un solo uso. El monto SIEMPRE lo pone el backend según el plan.

checkouts_by_business = SlidingWindowLimiter(10, 3600)
TRIAL_ALREADY_USED = "TRIAL_ALREADY_USED"
# La solicitud pudo llegar a Mercado Pago aunque no recibiéramos la respuesta: no se invita a pagar otra vez.
UNCONFIRMED_PAYMENT = "Mercado Pago no respondió a tiempo. Espera unos minutos y revisa tu plan antes de intentar otra vez: si el pago entró, se activa solo."


def _own_checkout_ready() -> bool:
    return bool(mp.is_configured() and config.MERCADOPAGO_PUBLIC_KEY and config.PUBLIC_APP_URL.startswith("https://"))


@router.get("/api/subscription/checkout-config")
def checkout_config():
    _require_owner()
    with connection() as conn:
        trial = trial_available(conn, current_business_id())
    ready = _own_checkout_ready()
    return {"enabled": ready, "publicKey": config.MERCADOPAGO_PUBLIC_KEY if ready else None, "trialAvailable": trial,
            "plans": [{"id": p["id"], "name": p["name"], "priceCOP": p["priceCOP"], "trialDays": p["trialDays"]} for p in SUBSCRIPTION_PLANS.values()]}


def _start_own_checkout(plan_id: str, channel: str, with_trial_requested: bool = False) -> tuple[dict, str, str, bool, datetime | None]:
    """Valida y crea el intento. Devuelve plan, negocio, intento, si lleva prueba y la fecha del primer cobro si se aplaza."""
    identity = _require_owner()
    business_id = current_business_id()
    if not _own_checkout_ready():
        raise HTTPException(503, "El pago en línea aún no está configurado. Escríbenos desde Soporte para activar tu plan.")
    wait = checkouts_by_business.acquire(business_id)
    if wait:
        raise too_many_attempts(wait, "Demasiados intentos de pago seguidos.")
    plan = SUBSCRIPTION_PLANS[plan_id]
    with connection() as conn:
        seen = billing.ensure_nothing_in_flight(conn, business_id)
    billing.clear_unfinished_checkouts(business_id, plan_id)

    def start(conn):
        billing.ensure_nothing_in_flight(conn, business_id, seen)
        current = subscription_for_business(conn, business_id)
        same_plan = current["inForce"] and current["plan"]["id"] == plan_id
        if same_plan and current["mercadoPagoLinked"]:
            raise HTTPException(409, f"Tu plan {plan['name']} ya se renueva automáticamente con Mercado Pago.")
        with_trial = bool(with_trial_requested and plan["trialDays"] and trial_available(conn, business_id) and not current["inForce"])
        # Ya pagó este mes: la tarjeta empieza a cobrar cuando termine, no hoy.
        expires = parse_utc(current["expiresAt"])
        first_charge = expires if channel == "card" and same_plan and expires and expires > datetime.now(timezone.utc) + timedelta(hours=1) else None
        return new_intent(conn, business_id, plan_id, with_trial, identity["id"], channel), with_trial, first_charge

    intent_id, with_trial, first_charge = billing.in_transaction(start)
    return plan, business_id, intent_id, with_trial, first_charge


class CardSubscriptionPayload(BaseModel):
    planId: Literal["entrepreneur", "business", "enterprise"]
    cardTokenId: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9]+$")
    payerEmail: str = _email_field()
    useTrial: bool = True


@router.post("/api/subscription/card")
def subscribe_with_card(payload: CardSubscriptionPayload):
    """Suscripción con renovación automática a tarjeta, creada desde el formulario propio."""
    plan, business_id, intent_id, with_trial, first_charge = _start_own_checkout(payload.planId, "card", payload.useTrial)
    recurring: dict = {"frequency": 1, "frequency_type": "months", "transaction_amount": plan["priceCOP"], "currency_id": "COP"}
    if with_trial:
        # La prueba se implementa retrasando el primer cobro: Mercado Pago valida la tarjeta hoy y cobra en 30 días.
        first_charge = datetime.now(timezone.utc) + timedelta(days=plan["trialDays"])
    if first_charge:
        recurring["start_date"] = first_charge.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    body = {"reason": f"Manager Stock · {plan['name']}", "external_reference": intent_id, "payer_email": str(payload.payerEmail),
            "card_token_id": payload.cardTokenId, "auto_recurring": recurring, "back_url": f"{config.PUBLIC_APP_URL}/subscription",
            "status": "authorized"}
    try:
        pre = mp.create_preapproval(body)
    except mp.MercadoPagoRejected as exc:
        billing.resolve_intent(intent_id)
        raise _rejected(exc, "Mercado Pago no aceptó la tarjeta. Revisa los datos o intenta con otra.") from exc
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, UNCONFIRMED_PAYMENT) from exc
    pre_id = str(pre["id"])
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            register_own_preapproval(conn, pre_id, business_id, payload.planId, with_trial, intent_id, deferred=bool(first_charge and not with_trial))
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            conn.execute("UPDATE subscription_checkout_intents SET used_at=?,resolved_at=? WHERE id=?", (now, now, intent_id))
            outcome = sync_preapproval(conn, pre, business_hint=business_id)
            # «already_linked»: el aviso de Mercado Pago llegó antes que su respuesta y ya activó la prueba.
            if with_trial and outcome["result"] == "already_linked":
                outcome = {**outcome, "result": "trial_started"}
            trial_refused = with_trial and outcome["result"] != "trial_started"
            if not trial_refused:
                audit(conn, "subscription_card_checkout", "subscription", business_id, {"planId": payload.planId, "result": outcome["result"]})
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        result = subscription_for_business(conn, business_id)
    if trial_refused:
        # Esa cuenta de Mercado Pago ya usó la prueba: no dejamos una suscripción con 30 días sin cobro.
        cancel_previous_preapproval(business_id, pre_id)
        return JSONResponse(status_code=409, content={
            "detail": "Esta cuenta de Mercado Pago ya usó el mes gratis. Vuelve a ingresar la tarjeta para suscribirte sin prueba.",
            "code": TRIAL_ALREADY_USED})
    if outcome.get("previousPreapproval"):
        cancel_previous_preapproval(business_id, outcome["previousPreapproval"])
    return {**result, "mercadoPagoResult": outcome["result"]}


def _rejected(exc: mp.MercadoPagoRejected, message: str) -> HTTPException:
    """401/403 es un problema de nuestras credenciales, no de la tarjeta del cliente."""
    if exc.status_code in {401, 403}:
        return HTTPException(503, "El pago en línea no está disponible en este momento y no se hizo ningún cobro. Escríbenos desde Soporte.")
    return HTTPException(422, message)


class PayerIdentification(BaseModel):
    type: str = Field(min_length=1, max_length=10, pattern=r"^[A-Za-z]+$")
    number: str = Field(min_length=3, max_length=20, pattern=r"^[0-9A-Za-z-]+$")


class PayerAddress(BaseModel):
    zip_code: str | None = Field(default=None, max_length=12)
    street_name: str | None = Field(default=None, max_length=120)
    street_number: str | None = Field(default=None, max_length=20)
    neighborhood: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=80)
    federal_unit: str | None = Field(default=None, max_length=80)


class PayerPhone(BaseModel):
    area_code: str | None = Field(default=None, max_length=6, pattern=r"^[0-9]*$")
    number: str | None = Field(default=None, max_length=15, pattern=r"^[0-9]*$")


class PaymentPayer(BaseModel):
    email: str = _email_field()
    entity_type: Literal["individual", "association"] | None = None
    first_name: str | None = Field(default=None, max_length=80)
    last_name: str | None = Field(default=None, max_length=80)
    identification: PayerIdentification | None = None
    address: PayerAddress | None = None
    phone: PayerPhone | None = None


class PaymentFormData(BaseModel):
    """Solo los campos que entrega el Payment Brick; el monto NO se acepta del navegador."""
    payment_method_id: str = Field(min_length=2, max_length=40, pattern=r"^[a-z0-9_]+$")
    token: str | None = Field(default=None, min_length=8, max_length=64, pattern=r"^[A-Za-z0-9]+$")
    issuer_id: str | None = Field(default=None, max_length=20, pattern=r"^[0-9]*$")
    installments: int | None = Field(default=None, ge=1, le=36)
    payer: PaymentPayer
    financial_institution: str | None = Field(default=None, max_length=20, pattern=r"^[0-9A-Za-z]+$")


class OneTimePaymentPayload(BaseModel):
    planId: Literal["entrepreneur", "business", "enterprise"]
    formData: PaymentFormData


@router.post("/api/subscription/payment")
def pay_one_month(payload: OneTimePaymentPayload, request: Request):
    """Pago de un mes con PSE (incluye Nequi y billeteras de bancos), Efecty o tarjeta, sin renovación automática."""
    plan, business_id, intent_id, _, _ = _start_own_checkout(payload.planId, "payment")
    form = payload.formData
    payer = form.payer.model_dump(exclude_none=True, mode="json")
    body: dict = {
        "transaction_amount": plan["priceCOP"],
        "description": f"Manager Stock · Plan {plan['name']} (1 mes)",
        "payment_method_id": form.payment_method_id,
        "external_reference": intent_id,
        "statement_descriptor": "MANAGERSTOCK",
        "payer": payer,
        "callback_url": f"{config.PUBLIC_APP_URL}/subscription?pago=pendiente",
        "additional_info": {"ip_address": client_ip(request)},
    }
    if form.token:
        body["token"] = form.token
        body["installments"] = form.installments or 1
    if form.issuer_id:
        body["issuer_id"] = form.issuer_id
    if form.financial_institution:
        body["transaction_details"] = {"financial_institution": form.financial_institution}
    try:
        payment = mp.create_payment(body, idempotency_key=intent_id)
    except mp.MercadoPagoRejected as exc:
        billing.resolve_intent(intent_id)
        raise _rejected(exc, "Mercado Pago no aceptó el pago. Revisa los datos o elige otro medio.") from exc
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, UNCONFIRMED_PAYMENT) from exc
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            # La respuesta viene directo de la API de Mercado Pago (no del navegador).
            outcome = sync_payment(conn, payment)
            audit(conn, "subscription_payment_checkout", "subscription", business_id,
                  {"planId": payload.planId, "paymentId": str(payment.get("id")), "status": str(payment.get("status")), "method": form.payment_method_id})
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        result = subscription_for_business(conn, business_id)
    if outcome.get("previousPreapproval"):
        cancel_previous_preapproval(business_id, outcome["previousPreapproval"])
    status = str(payment.get("status") or "")
    if status == "rejected":
        raise HTTPException(422, REJECTION_MESSAGES.get(str(payment.get("status_detail") or ""), "El pago fue rechazado. Revisa los datos o intenta con otro medio de pago."))
    return {**result, "paymentStatus": status, "mercadoPagoResult": outcome["result"], "redirectUrl": ticket_url(payment)}


REJECTION_MESSAGES = {
    "cc_rejected_insufficient_amount": "La tarjeta no tiene cupo o saldo suficiente. Intenta con otra o paga por PSE.",
    "cc_rejected_bad_filled_security_code": "El código de seguridad (CVV) no es correcto.",
    "cc_rejected_bad_filled_date": "La fecha de vencimiento no es correcta.",
    "cc_rejected_bad_filled_card_number": "El número de la tarjeta no es correcto.",
    "cc_rejected_bad_filled_other": "Algún dato de la tarjeta no es correcto. Revísalo e intenta de nuevo.",
    "cc_rejected_call_for_authorize": "Tu banco pide que autorices este pago. Comunícate con él e intenta de nuevo.",
    "cc_rejected_card_disabled": "La tarjeta no está activa. Comunícate con tu banco.",
    "cc_rejected_duplicated_payment": "Ya hiciste un pago por este valor. Revisa tu historial antes de repetirlo.",
    "cc_rejected_max_attempts": "Llegaste al límite de intentos con esta tarjeta. Usa otra o paga por PSE.",
}


# --- Administrar la suscripción ----------------------------------------------------

refreshes_by_business = SlidingWindowLimiter(20, 600)
changes_by_business = SlidingWindowLimiter(10, 3600)


def _owner_change() -> tuple[str, str]:
    identity = _require_owner()
    business_id = current_business_id()
    wait = changes_by_business.acquire(business_id)
    if wait:
        raise too_many_attempts(wait, "Demasiados cambios seguidos.")
    return business_id, identity["id"]


def _audit_owner(action: str, business_id: str, details: dict) -> None:
    with connection() as conn:
        audit(conn, action, "subscription", business_id, details)


@router.get("/api/subscription/payments")
def subscription_payments():
    _require_owner()
    with connection() as conn:
        return billing.payment_history(conn, current_business_id())


@router.post("/api/subscription/refresh")
def refresh_subscription():
    """Consulta Mercado Pago ahora mismo (p. ej. al volver del banco), sin esperar el webhook."""
    _require_owner()
    business_id = current_business_id()
    wait = refreshes_by_business.acquire(business_id)
    if wait:
        raise too_many_attempts(wait, "Demasiadas consultas seguidas.")
    if mp.is_configured():
        try:
            billing.refresh_business(business_id)
        except mp.MercadoPagoError as exc:
            raise HTTPException(502, billing.MP_UNAVAILABLE) from exc
    with connection() as conn:
        return subscription_for_business(conn, business_id)


@router.post("/api/subscription/cancel")
def cancel_subscription():
    """Cancela la renovación automática. Conserva el plan hasta la fecha ya pagada."""
    business_id, user_id = _owner_change()
    result = billing.cancel_renewal(business_id)
    _audit_owner("subscription_renewal_cancelled", business_id, {"by": user_id, "expiresAt": result["expiresAt"]})
    return result


@router.post("/api/subscription/cancel-pending")
def cancel_pending_subscription():
    """Descarta un pago o cambio de plan sin terminar. El plan vigente no cambia."""
    business_id, user_id = _owner_change()
    billing.cancel_pending_checkout(business_id)
    _audit_owner("subscription_request_cancelled", business_id, {"by": user_id})
    with connection() as conn:
        return subscription_for_business(conn, business_id)


class ChangeCardPayload(BaseModel):
    cardTokenId: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9]+$")


@router.put("/api/subscription/card")
def change_subscription_card(payload: ChangeCardPayload):
    """Cambia la tarjeta de los próximos cobros sin cancelar la suscripción."""
    business_id, user_id = _owner_change()
    with connection() as conn:
        subscription_for_business(conn, business_id)
        row = conn.execute("SELECT mp_preapproval_id FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
    if not row["mp_preapproval_id"]:
        raise HTTPException(409, "Tu plan no tiene renovación automática. Elige pagar con tarjeta para activarla.")
    try:
        mp.update_preapproval_card(row["mp_preapproval_id"], payload.cardTokenId)
    except mp.MercadoPagoRejected as exc:
        raise HTTPException(422, "Mercado Pago no aceptó la tarjeta. Revisa los datos o intenta con otra.") from exc
    except mp.MercadoPagoError as exc:
        raise HTTPException(502, billing.MP_UNAVAILABLE) from exc
    with connection() as conn:
        conn.execute("UPDATE business_subscriptions SET payment_failed_at=NULL WHERE business_id=?", (business_id,))
        audit(conn, "subscription_card_changed", "subscription", business_id, {"by": user_id})
        return subscription_for_business(conn, business_id)


class RefundRequestPayload(BaseModel):
    paymentId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    reason: str = Field(min_length=5, max_length=500)


@router.post("/api/subscription/refund-request")
def request_subscription_refund(payload: RefundRequestPayload):
    """El propietario pide el reembolso; lo aprueba SUPERADMIN."""
    business_id, user_id = _owner_change()
    billing.request_refund(business_id, payload.paymentId, payload.reason.strip())
    _audit_owner("subscription_refund_requested", business_id, {"paymentId": payload.paymentId, "by": user_id})
    with connection() as conn:
        return billing.payment_history(conn, business_id)


# --- Webhook ---------------------------------------------------------------------

WEBHOOK_PATH = "/api/webhooks/mercadopago"


def _log_event(topic: str, resource_id: str, request_id: str | None, result: str) -> None:
    with connection() as conn:
        conn.execute("INSERT INTO mp_webhook_events (topic,resource_id,request_id,result) VALUES (?,?,?,?)",
                     (topic[:60], resource_id[:64], (request_id or "")[:120] or None, result[:60]))


@router.post(WEBHOOK_PATH)
async def mercadopago_webhook(request: Request):
    """Notificaciones de Mercado Pago. Firma obligatoria; el contenido se vuelve a consultar en la API."""
    wait = webhooks_by_ip.acquire(client_ip(request))
    if wait:
        raise too_many_attempts(wait, "Demasiadas notificaciones.")
    secret = config.MERCADOPAGO_WEBHOOK_SECRET
    if not secret or not mp.is_configured():
        raise HTTPException(503, "Webhook de Mercado Pago no configurado.")
    raw = await request.body()
    if len(raw) > MAX_WEBHOOK_BODY_BYTES:
        raise HTTPException(413, "Notificación demasiado grande.")
    try:
        body = json.loads(raw or b"{}")
    except (ValueError, UnicodeDecodeError):
        body = {}
    if not isinstance(body, dict):
        body = {}
    query = request.query_params
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    data_id = mp.valid_id(query.get("data.id") or data.get("id") or query.get("id"))
    topic = str(query.get("type") or body.get("type") or query.get("topic") or body.get("topic") or "")[:60]
    request_id = request.headers.get("x-request-id")
    if not mp.verify_webhook_signature(request.headers.get("x-signature"), request_id, query.get("data.id") or (data_id or None), secret):
        logger.warning("Webhook de Mercado Pago con firma inválida desde %s", client_ip(request))
        raise HTTPException(401, "Firma inválida.")
    if not data_id:
        return {"received": True, "result": "ignored"}

    previous: tuple[str, str | None] | None = None
    try:
        if topic in {"subscription_preapproval", "preapproval"}:
            pre = mp.get_preapproval(data_id)
            payments = _approved_payments(data_id) if pre.get("status") == "authorized" else []
            with connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    outcome = sync_preapproval(conn, pre)
                    for payment in payments:
                        paid = sync_authorized_payment(conn, payment)
                        if paid["result"] == "payment_applied":
                            outcome = {**outcome, "result": "payment_applied", "previousPreapproval": paid["previousPreapproval"] or outcome.get("previousPreapproval")}
                    conn.commit()
                except BaseException:
                    conn.rollback()
                    raise
        elif topic in {"subscription_authorized_payment", "authorized_payment"}:
            payment = mp.get_authorized_payment(data_id)
            pre_id = mp.valid_id(payment.get("preapproval_id"))
            pre = mp.get_preapproval(pre_id) if pre_id else None
            with connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    if pre is not None:
                        sync_preapproval(conn, pre)
                    outcome = sync_authorized_payment(conn, payment)
                    conn.commit()
                except BaseException:
                    conn.rollback()
                    raise
        elif topic in {"topic_chargebacks_wh", "chargebacks"}:
            outcome = {"result": "chargeback_unknown_payment", "businessId": None}
            for payment_id in mp.chargeback_payments(data_id):
                outcome = billing.refresh_payment(payment_id)
            outcome = {**outcome, "previousPreapproval": None}  # refresh_payment ya canceló la suscripción
        elif topic == "payment":
            payment = mp.get_payment(data_id)
            with connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    outcome = sync_payment(conn, payment)
                    conn.commit()
                except BaseException:
                    conn.rollback()
                    raise
        else:
            _log_event(topic or "unknown", data_id, request_id, "ignored_topic")
            return {"received": True, "result": "ignored"}
    except mp.MercadoPagoError as exc:
        _log_event(topic, data_id, request_id, "mp_unavailable")
        # 5xx: Mercado Pago reintenta la notificación más tarde.
        raise HTTPException(502, "No se pudo consultar Mercado Pago.") from exc
    except HTTPException as exc:
        # Datos que no corresponden a nuestros planes: se registra y se responde 200 para que no reintente.
        _log_event(topic, data_id, request_id, f"rejected_{exc.status_code}")
        return {"received": True, "result": "rejected"}

    _log_event(topic, data_id, request_id, outcome["result"])
    if outcome.get("businessId"):
        with connection() as conn:
            conn.execute("INSERT INTO audit_log (business_id,action,entity_type,entity_id,details) VALUES (?,?,?,?,?)",
                         (outcome["businessId"], f"mercadopago_{outcome['result']}", "subscription", outcome["businessId"],
                          json.dumps({"topic": topic, "resourceId": data_id}, ensure_ascii=False)))
        previous = (outcome["businessId"], outcome.get("previousPreapproval"))
    if previous and previous[1]:
        cancel_previous_preapproval(*previous)
    return {"received": True, "result": outcome["result"]}


# --- SUPERADMIN ------------------------------------------------------------------

class PlatformSubscriptionActionPayload(BaseModel):
    # confirm_payment: activa la solicitud pendiente del propietario.
    # renew: registra el cobro de un periodo (o una cortesía) sin solicitud.
    # cancel_request: descarta la solicitud pendiente sin tocar el plan vigente.
    # cancel_renewal: detiene los cobros automáticos (p. ej. un negocio suspendido).
    # link_mercadopago: asocia y sincroniza una suscripción de Mercado Pago (pagos sin asociar).
    action: Literal["confirm_payment", "renew", "cancel_request", "link_mercadopago", "cancel_renewal"]
    paymentReference: str | None = Field(default=None, min_length=4, max_length=120)
    planId: Literal["entrepreneur", "business", "enterprise"] | None = None
    preapprovalId: str | None = Field(default=None, min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")


@router.get("/api/platform/subscriptions")
def platform_subscriptions():
    with connection() as conn:
        businesses = conn.execute("SELECT id,name FROM businesses ORDER BY name COLLATE NOCASE").fetchall()
        output = []
        for business in businesses:
            subscription = subscription_for_business(conn, business["id"])
            output.append({**subscription, "businessName": business["name"], "lastPayment": last_payment(conn, business["id"])})
        return output


@router.get("/api/platform/subscriptions/unlinked")
def platform_unlinked_preapprovals():
    """Suscripciones de Mercado Pago recibidas que no se pudieron asociar a ningún negocio."""
    with connection() as conn:
        rows = conn.execute("SELECT preapproval_id,plan_id,status,amount_cop,created_at,updated_at FROM mp_preapprovals WHERE business_id IS NULL ORDER BY updated_at DESC LIMIT 200").fetchall()
    return [{"preapprovalId": r["preapproval_id"], "planId": r["plan_id"], "status": r["status"], "amountCOP": r["amount_cop"],
             "createdAt": r["created_at"], "updatedAt": r["updated_at"]} for r in rows]


def _plan_to_renew(conn, business_id: str, row, requested: str | None) -> str:
    if requested:
        return requested
    if row["plan_id"] in SUBSCRIPTION_PLANS and row["status"] in PLAN_IN_FORCE_STATES:
        return row["plan_id"]
    previous = last_payment(conn, business_id)
    if previous:
        return previous["planId"]  # p. ej. el plan venció porque el pago del mes se registró tarde
    raise HTTPException(422, "Indica el plan pagado: el negocio no tiene un plan de pago vigente ni pagos anteriores.")


@router.patch("/api/platform/subscriptions/{business_id}")
def platform_update_subscription(business_id: str, payload: PlatformSubscriptionActionPayload):
    identity = current_identity()
    if identity["role"] != "superadmin":
        raise HTTPException(403, "Solo SUPERADMIN puede gestionar solicitudes de suscripción.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if payload.action == "cancel_renewal":
        with connection() as conn:
            if not conn.execute("SELECT 1 FROM businesses WHERE id=?", (business_id,)).fetchone():
                raise HTTPException(404, "Negocio no encontrado.")
        result = billing.cancel_renewal(business_id)
        _audit_platform("subscription_renewal_cancelled", business_id, {})
        return result
    pre = None
    payments: list[dict] = []
    if payload.action == "link_mercadopago":
        if not payload.preapprovalId:
            raise HTTPException(422, "Indica el id de la suscripción de Mercado Pago.")
        try:
            pre = mp.get_preapproval(payload.preapprovalId)
        except mp.MercadoPagoError as exc:
            raise HTTPException(502, "No se pudo consultar la suscripción en Mercado Pago.") from exc
        payments = _approved_payments(payload.preapprovalId)
    previous = None
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            if not conn.execute("SELECT 1 FROM businesses WHERE id=?", (business_id,)).fetchone():
                raise HTTPException(404, "Negocio no encontrado.")
            subscription_for_business(conn, business_id)  # crea el registro y normaliza vencimientos
            row = conn.execute("SELECT * FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
            if payload.action == "confirm_payment":
                if row["status"] != "pending_payment" or not row["pending_plan_id"]:
                    raise HTTPException(409, "No existe una solicitud de pago pendiente para este negocio.")
                result = apply_verified_payment(conn, business_id, row["pending_plan_id"], payload.paymentReference or "", identity["id"])
                action = "subscription_payment_manually_verified"
                details = {**result, "verificationMode": "manual_by_superadmin"}
            elif payload.action == "renew":
                if row["status"] == "pending_payment" and row["pending_plan_id"]:
                    raise HTTPException(409, "Hay una solicitud de cambio de plan pendiente: confírmala o cancélala antes de renovar.")
                plan_id = _plan_to_renew(conn, business_id, row, payload.planId)
                result = apply_verified_payment(conn, business_id, plan_id, payload.paymentReference or "", identity["id"])
                action = "subscription_renewed"
                details = {**result, "verificationMode": "manual_by_superadmin"}
            elif payload.action == "link_mercadopago":
                outcome = sync_preapproval(conn, pre, business_hint=business_id)
                for payment in payments:
                    paid = sync_authorized_payment(conn, payment)
                    if paid["result"] == "payment_applied":
                        outcome = {**outcome, "result": "payment_applied", "previousPreapproval": paid["previousPreapproval"] or outcome.get("previousPreapproval")}
                previous = outcome.get("previousPreapproval")
                action = "subscription_mercadopago_linked"
                details = {"preapprovalId": payload.preapprovalId, "result": outcome["result"]}
            else:
                if row["status"] != "pending_payment":
                    raise HTTPException(409, "No existe una solicitud de pago pendiente para este negocio.")
                conn.execute("UPDATE business_subscriptions SET status='active',pending_plan_id=NULL,updated_at=? WHERE business_id=?", (now, business_id))
                action = "subscription_request_cancelled"
                details = {"cancelledPlanId": row["pending_plan_id"]}
            conn.execute("INSERT INTO platform_audit (actor_id,action,entity_id,details) VALUES (?,?,?,?)", (identity["id"], action, business_id, json.dumps(details, ensure_ascii=False)))
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        result_sub = subscription_for_business(conn, business_id)
    if previous:
        cancel_previous_preapproval(business_id, previous)
    return result_sub


def _audit_platform(action: str, business_id: str, details: dict) -> None:
    with connection() as conn:
        conn.execute("INSERT INTO platform_audit (actor_id,action,entity_id,details) VALUES (?,?,?,?)",
                     (current_identity()["id"], action, business_id, json.dumps(details, ensure_ascii=False)))


@router.get("/api/platform/subscription-payments/review")
def platform_payments_to_review():
    """Reembolsos pedidos por los propietarios y pagos con algo por resolver."""
    with connection() as conn:
        return billing.payments_to_review(conn)


@router.get("/api/platform/subscriptions/{business_id}/payments")
def platform_business_payments(business_id: str):
    with connection() as conn:
        return billing.payment_history(conn, business_id)


class PlatformRefundPayload(BaseModel):
    paymentId: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    action: Literal["refund", "decline"]


@router.post("/api/platform/subscriptions/{business_id}/refund")
def platform_refund(business_id: str, payload: PlatformRefundPayload):
    """Reembolso total de un pago de Mercado Pago, o rechazo de la solicitud del propietario."""
    if current_identity()["role"] != "superadmin":
        raise HTTPException(403, "Solo SUPERADMIN puede reembolsar pagos.")
    if payload.action == "decline":
        billing.decline_refund(business_id, payload.paymentId)
        result = "declined"
    else:
        result = billing.refund(business_id, payload.paymentId)
    _audit_platform(f"subscription_refund_{result}", business_id, {"paymentId": payload.paymentId})
    return {"result": result}
