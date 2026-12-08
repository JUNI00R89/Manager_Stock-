"""Cliente mínimo y validaciones de Mercado Pago (suscripciones / preapproval).

Principios de seguridad:
- Nunca se confía en lo que llega por el navegador ni en el cuerpo del webhook:
  cada suscripción o cobro se vuelve a consultar en la API de Mercado Pago con el
  access token del backend antes de activar nada.
- El webhook se valida con la firma HMAC-SHA256 de la cabecera x-signature.
- Los identificadores que se usan para armar URLs se validan con una lista blanca
  de caracteres (no hay forma de inyectar rutas o hosts).
- El access token nunca se registra en logs ni se devuelve al cliente.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import httpx

from backend.core import config

logger = logging.getLogger("manager_stock.mercadopago")

ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MP_PLAN_ID_PATTERN = re.compile(r"^[A-Za-z0-9]{8,64}$")
TIMEOUT_SECONDS = 10.0
# Las pruebas reemplazan el transporte por un httpx.MockTransport; en producción es None.
_transport: httpx.BaseTransport | None = None


class MercadoPagoError(Exception):
    """Fallo al consultar Mercado Pago (red, credenciales o respuesta inesperada)."""


def valid_id(value: object) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text if ID_PATTERN.fullmatch(text) else None


def parse_plan_link(raw: str | None) -> dict | None:
    """Valida un link de suscripción de Mercado Pago y extrae su preapproval_plan_id.

    Solo se aceptan https:// en dominios de Mercado Pago, sin usuario/contraseña ni
    puerto, y con un preapproval_plan_id bien formado. Cualquier otra cosa se ignora.
    """
    value = (raw or "").strip()
    if not value or any(ch.isspace() for ch in value):
        return None
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port:
        return None
    if (parsed.hostname or "").lower() not in config.MERCADOPAGO_ALLOWED_LINK_HOSTS:
        return None
    plan_ids = parse_qs(parsed.query).get("preapproval_plan_id", [])
    if len(plan_ids) != 1 or not MP_PLAN_ID_PATTERN.fullmatch(plan_ids[0]):
        return None
    return {"url": value, "mpPlanId": plan_ids[0]}


def configured_link(link_key: str) -> dict | None:
    return parse_plan_link(config.SUBSCRIPTION_PAYMENT_LINKS.get(link_key))


def plan_for_mp_plan(mp_plan_id: str | None) -> tuple[str, bool] | None:
    """(plan interno, link con prueba) para un preapproval_plan_id configurado; None si es desconocido."""
    if not mp_plan_id:
        return None
    for link_key in config.SUBSCRIPTION_PAYMENT_LINKS:
        link = configured_link(link_key)
        if link and hmac.compare_digest(link["mpPlanId"], str(mp_plan_id)):
            plan_id = "entrepreneur" if link_key.startswith("entrepreneur") else link_key
            return plan_id, link_key == "entrepreneur"
    return None


def checkout_url(link: dict, intent_id: str) -> str:
    """Link del plan con external_reference = id del intento (opaco, no revela el negocio)."""
    parsed = urlparse(link["url"])
    query = [(k, v) for k, values in parse_qs(parsed.query).items() for v in values if k != "external_reference"]
    query.append(("external_reference", intent_id))
    return urlunparse(parsed._replace(query=urlencode(query)))


def is_configured() -> bool:
    return bool(config.MERCADOPAGO_ACCESS_TOKEN)


def verify_webhook_signature(x_signature: str | None, x_request_id: str | None, data_id: str | None, secret: str) -> bool:
    """Valida x-signature ("ts=...,v1=...") según la documentación de Mercado Pago.

    manifest = "id:{data.id};request-id:{x-request-id};ts:{ts};" (se omite cada par ausente).
    """
    if not secret or not x_signature:
        return False
    parts: dict[str, str] = {}
    for chunk in x_signature.split(","):
        key, sep, value = chunk.strip().partition("=")
        if sep:
            parts[key.strip()] = value.strip()
    ts, received = parts.get("ts"), parts.get("v1")
    if not ts or not received or not ts.isdigit() or not re.fullmatch(r"[0-9a-fA-F]{64}", received):
        return False
    manifest = ""
    if data_id:
        # Mercado Pago firma los ids alfanuméricos en minúsculas.
        manifest += f"id:{data_id.lower() if data_id.isalnum() else data_id};"
    if x_request_id:
        manifest += f"request-id:{x_request_id};"
    manifest += f"ts:{ts};"
    expected = hmac.new(secret.encode("utf-8"), manifest.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, received.lower())


def normal_status(value: object) -> str:
    status = str(value or "").lower()
    return "cancelled" if status == "canceled" else status


def payer_key(payer_id: object) -> str | None:
    """Hash del pagador: permite limitar la prueba gratis sin guardar su identificador."""
    if payer_id in (None, "", 0):
        return None
    return hashlib.sha256(f"mp-payer:{payer_id}".encode("utf-8")).hexdigest()


class MercadoPagoRejected(MercadoPagoError):
    """Mercado Pago respondió 4xx a una operación (p. ej. tarjeta o datos rechazados)."""

    def __init__(self, status_code: int, cause: str):
        super().__init__(f"Mercado Pago rechazó la operación ({status_code}).")
        self.status_code = status_code
        self.cause = cause


def _error_cause(response: httpx.Response) -> str:
    """Código corto del error de Mercado Pago (nunca el cuerpo completo: puede traer datos del pagador)."""
    try:
        body = response.json()
    except ValueError:
        return ""
    if not isinstance(body, dict):
        return ""
    causes = body.get("cause")
    if isinstance(causes, list) and causes and isinstance(causes[0], dict):
        return str(causes[0].get("code") or causes[0].get("description") or "")[:80]
    return str(body.get("message") or body.get("error") or "")[:80]


def _request(method: str, path: str, *, params: dict | None = None, json: dict | None = None,
             idempotency_key: str | None = None, accept: tuple[int, ...] = ()) -> dict:
    if not is_configured():
        raise MercadoPagoError("Mercado Pago no está configurado (falta MERCADOPAGO_ACCESS_TOKEN).")
    headers = {"Authorization": f"Bearer {config.MERCADOPAGO_ACCESS_TOKEN}", "Accept": "application/json"}
    if idempotency_key:
        headers["X-Idempotency-Key"] = idempotency_key
    try:
        with httpx.Client(base_url=config.MERCADOPAGO_API_BASE, timeout=TIMEOUT_SECONDS, transport=_transport,
                          follow_redirects=False) as client:
            response = client.request(method, path, params=params, json=json, headers=headers)
    except httpx.HTTPError as exc:
        logger.warning("Mercado Pago no respondió (%s %s): %s", method, path, type(exc).__name__)
        raise MercadoPagoError("No fue posible comunicarse con Mercado Pago.") from exc
    if response.status_code == 404:
        raise MercadoPagoError("Mercado Pago no encontró el recurso.")
    if 400 <= response.status_code < 500 and method != "GET" and response.status_code not in accept:
        cause = _error_cause(response)
        if response.status_code in {401, 403}:
            logger.error("Mercado Pago no autorizó %s %s: revisa las credenciales (%s)", method, path, cause)
        logger.info("Mercado Pago rechazó %s %s (%s): %s", method, path, response.status_code, cause)
        raise MercadoPagoRejected(response.status_code, cause)
    if response.status_code >= 300 and response.status_code not in accept:
        logger.warning("Mercado Pago respondió %s a %s %s", response.status_code, method, path)
        raise MercadoPagoError(f"Mercado Pago respondió con error {response.status_code}.")
    try:
        body = response.json()
    except ValueError as exc:
        raise MercadoPagoError("Respuesta inválida de Mercado Pago.") from exc
    if not isinstance(body, dict):
        raise MercadoPagoError("Respuesta inválida de Mercado Pago.")
    return body


def get_preapproval(preapproval_id: str) -> dict:
    safe = valid_id(preapproval_id)
    if not safe:
        raise MercadoPagoError("Identificador de suscripción inválido.")
    body = _request("GET", f"/preapproval/{safe}")
    if str(body.get("id")) != safe:
        raise MercadoPagoError("Mercado Pago devolvió otra suscripción.")
    return body


def get_authorized_payment(authorized_payment_id: str) -> dict:
    safe = valid_id(authorized_payment_id)
    if not safe:
        raise MercadoPagoError("Identificador de cobro inválido.")
    body = _request("GET", f"/authorized_payments/{safe}")
    if str(body.get("id")) != safe:
        raise MercadoPagoError("Mercado Pago devolvió otro cobro.")
    return body


def search_authorized_payments(preapproval_id: str) -> list[dict]:
    safe = valid_id(preapproval_id)
    if not safe:
        return []
    found: list[dict] = []
    while len(found) < 240:  # Mercado Pago entrega máximo 12 por página; 240 cobros son 20 años
        body = _request("GET", "/authorized_payments/search", params={"preapproval_id": safe, "limit": 12, "offset": len(found)})
        results = body.get("results")
        page = [item for item in results if isinstance(item, dict)] if isinstance(results, list) else []
        found += page
        total = (body.get("paging") or {}).get("total") or 0
        if not page or len(found) >= total:
            break
    return found


def cancel_preapproval(preapproval_id: str) -> None:
    safe = valid_id(preapproval_id)
    if not safe:
        raise MercadoPagoError("Identificador de suscripción inválido.")
    try:
        body = _request("PUT", f"/preapproval/{safe}", json={"status": "cancelled"})
    except MercadoPagoRejected:
        # La documentación usa «canceled» y la API ha usado «cancelled». También puede estar ya cancelada.
        if normal_status(get_preapproval(safe).get("status")) == "cancelled":
            return
        body = _request("PUT", f"/preapproval/{safe}", json={"status": "canceled"})
    if normal_status(body.get("status")) != "cancelled" and normal_status(get_preapproval(safe).get("status")) != "cancelled":
        raise MercadoPagoError("Mercado Pago no confirmó la cancelación.")


def update_preapproval_card(preapproval_id: str, card_token_id: str) -> dict:
    safe = valid_id(preapproval_id)
    if not safe:
        raise MercadoPagoError("Identificador de suscripción inválido.")
    return _request("PUT", f"/preapproval/{safe}", json={"card_token_id": card_token_id})


def create_preapproval(body: dict) -> dict:
    """Suscripción con cobro automático a tarjeta (card_token_id del formulario seguro de Mercado Pago)."""
    created = _request("POST", "/preapproval", json=body)
    if not valid_id(created.get("id")):
        raise MercadoPagoError("Mercado Pago no devolvió la suscripción creada.")
    return created


# --- Pagos de un mes (API de Orders) ---------------------------------------------------
# Un pago de un mes es una «order» (ORD...). Los cobros de suscripciones son pagos numéricos de /v1/payments.
ORDER_STATUS = {"processed": "approved", "refunded": "refunded", "charged_back": "charged_back", "canceled": "cancelled", "failed": "rejected",
                "action_required": "pending"}


def is_order(payment_id: object) -> bool:
    return str(payment_id).startswith("ORD")


def _order_as_payment(order: dict) -> dict:
    """La order con los mismos campos que un pago de /v1/payments, para procesar todo por un solo camino."""
    transactions = order.get("transactions") if isinstance(order.get("transactions"), dict) else {}
    payment = next((p for p in transactions.get("payments") or [] if isinstance(p, dict)), {})
    method = payment.get("payment_method") if isinstance(payment.get("payment_method"), dict) else {}
    return {"id": order.get("id"), "external_reference": order.get("external_reference"), "status": ORDER_STATUS.get(str(order.get("status")), "in_process"),
            "status_detail": payment.get("status_detail") or order.get("status_detail"), "transaction_amount": order.get("total_amount"),
            "transaction_amount_refunded": payment.get("refunded_amount"), "currency_id": order.get("currency"), "date_created": order.get("created_date"),
            "payment_method_id": method.get("id"), "ticket_url": method.get("redirect_url") or method.get("ticket_url")}


def create_payment(order: dict, idempotency_key: str) -> dict:
    """Pago único (PSE, Efecty, tarjeta). La llave de idempotencia evita cobrar dos veces si se reintenta."""
    created = _request("POST", "/v1/orders", json=order, idempotency_key=idempotency_key, accept=(402,))
    created = created["data"] if isinstance(created.get("data"), dict) else created  # 402: tarjeta rechazada
    if not valid_id(created.get("id")):
        raise MercadoPagoError("Mercado Pago no devolvió el pago creado.")
    return _order_as_payment(created)


def get_payment(payment_id: str) -> dict:
    safe = valid_id(payment_id)
    if not safe:
        raise MercadoPagoError("Identificador de pago inválido.")
    body = _request("GET", f"/v1/orders/{safe}" if is_order(safe) else f"/v1/payments/{safe}")
    if str(body.get("id")) != safe:
        raise MercadoPagoError("Mercado Pago devolvió otro pago.")
    return _order_as_payment(body) if is_order(safe) else body


def search_orders(external_reference: str) -> list[dict]:
    safe = valid_id(external_reference)
    if not safe:
        return []
    now = datetime.now(timezone.utc)
    params = {"external_reference": safe, "begin_date": f"{now - timedelta(days=180):%Y-%m-%dT%H:%M:%SZ}", "end_date": f"{now + timedelta(days=1):%Y-%m-%dT%H:%M:%SZ}"}
    results = _request("GET", "/v1/orders", params=params).get("data")
    return [_order_as_payment(o) for o in results if isinstance(o, dict) and str(o.get("external_reference")) == safe] if isinstance(results, list) else []


def search_payments(external_reference: str) -> list[dict]:
    safe = valid_id(external_reference)
    if not safe:
        return []
    results = _request("GET", "/v1/payments/search", params={"external_reference": safe, "limit": 50}).get("results")
    return [p for p in results if isinstance(p, dict) and str(p.get("external_reference")) == safe] if isinstance(results, list) else []


def search_preapprovals(external_reference: str) -> list[dict]:
    safe = valid_id(external_reference)
    if not safe:
        return []
    # Mercado Pago ignora external_reference en esta búsqueda: se traen las más recientes y se filtra aquí.
    results = _request("GET", "/preapproval/search", params={"external_reference": safe, "sort": "date_created:desc", "limit": 50}).get("results")
    return [p for p in results if isinstance(p, dict) and str(p.get("external_reference")) == safe] if isinstance(results, list) else []


def cancel_payment(payment_id: str) -> dict:
    """Anula un pago que sigue pendiente (p. ej. un comprobante de Efecty sin pagar)."""
    safe = valid_id(payment_id)
    if not safe:
        raise MercadoPagoError("Identificador de pago inválido.")
    return _request("POST", f"/v1/orders/{safe}/cancel", idempotency_key=f"cancel-{safe}")


def refund_payment(payment_id: str, idempotency_key: str) -> dict:
    """Reembolso total: sin «amount» Mercado Pago devuelve todo el pago."""
    safe = valid_id(payment_id)
    if not safe:
        raise MercadoPagoError("Identificador de pago inválido.")
    if is_order(safe):
        return _request("POST", f"/v1/orders/{safe}/refund", idempotency_key=idempotency_key)
    return _request("POST", f"/v1/payments/{safe}/refunds", json={}, idempotency_key=idempotency_key)


def chargeback_payments(chargeback_id: str) -> list[str]:
    safe = valid_id(chargeback_id)
    if not safe:
        raise MercadoPagoError("Identificador de contracargo inválido.")
    payments = _request("GET", f"/v1/chargebacks/{safe}").get("payments")
    ids = [p.get("id") if isinstance(p, dict) else p for p in payments] if isinstance(payments, list) else []
    return [i for i in map(valid_id, ids) if i]
