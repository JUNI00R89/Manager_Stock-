"""Reglas de plan aplicadas en cada petición (sin acceso a la base de datos).

- effective_plan_id: el plan que rige ahora según el registro guardado (vencimientos incluidos).
- feature_for_request: la función de plan que exige una ruta, o None si es del núcleo.
- subscription_denial: el rechazo 402 que corresponde, o None si el plan permite la petición.

Estas reglas son la fuente de verdad: el frontend solo oculta o bloquea botones.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from backend.core.config import NO_PLAN, NO_PLAN_ID, SUBSCRIPTION_PLANS

PLAN_IN_FORCE_STATES = ("active", "pending_payment")
# Días que el plan sigue funcionando tras el vencimiento mientras entra el cobro. No aplican si se canceló.
GRACE_DAYS = 5

# (prefijo o ruta exacta, función requerida). Un patrón que termina en "*" es prefijo.
PLAN_FEATURE_ROUTES: tuple[tuple[str, str], ...] = (
    ("/api/custom-roles*", "custom_roles"),
    ("/api/products/import*", "product_import"),
    ("/api/inventory/purchase-orders*", "purchasing"),
    ("/api/inventory/price-history", "purchasing"),
    ("/api/inventory/replenishment", "purchasing"),
    ("/api/inventory/transfers*", "transfers"),
    ("/api/inventory/counts*", "inventory_counts"),
    ("/api/inventory/count-reviews*", "inventory_counts"),
    ("/api/inventory/count-products", "inventory_counts"),
    ("/api/audit", "audit_log"),
)

# Sin plan vigente el negocio queda en solo lectura, salvo estas rutas de escritura:
# sesión, gestión de la suscripción, soporte y la configuración inicial del negocio.
NO_PLAN_WRITE_ALLOWED_PREFIXES = ("/api/subscription", "/api/support/", "/api/auth/")
NO_PLAN_WRITE_ALLOWED_PATHS = {"/api/business/config"}

FEATURE_LABELS = {
    "custom_roles": "Roles personalizados",
    "product_import": "Importación masiva de productos",
    "purchasing": "Compras: órdenes, historial de precios y reabastecimiento",
    "transfers": "Traslados entre bodegas",
    "inventory_counts": "Conteos físicos con revisión",
    "audit_log": "Registro de actividad",
    "priority_support": "Soporte prioritario",
}


def _matches(pattern: str, path: str) -> bool:
    return path.startswith(pattern[:-1]) if pattern.endswith("*") else path == pattern


def parse_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace(" ", "T", 1).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def effective_plan_id(plan_id: str | None, status: str | None, expires_at: str | None, now: datetime | None = None,
                      cancelled_at: str | None = None) -> str:
    """Plan de pago vigente (días de gracia incluidos) o NO_PLAN_ID. Fechas inválidas fallan cerradas (sin plan)."""
    if plan_id not in SUBSCRIPTION_PLANS or status not in PLAN_IN_FORCE_STATES:
        return NO_PLAN_ID
    if expires_at is None:
        return plan_id  # activación manual sin vencimiento (solo SUPERADMIN o base de datos)
    expires = parse_utc(expires_at)
    grace = timedelta(0) if cancelled_at else timedelta(days=GRACE_DAYS)
    if expires is None or expires + grace <= (now or datetime.now(timezone.utc)):
        return NO_PLAN_ID
    return plan_id


def plan_record(plan_id: str) -> dict:
    return SUBSCRIPTION_PLANS.get(plan_id, NO_PLAN)


def feature_for_request(path: str) -> str | None:
    for pattern, feature in PLAN_FEATURE_ROUTES:
        if _matches(pattern, path):
            return feature
    return None


def cheapest_plan_with(feature: str) -> dict | None:
    candidates = [plan for plan in SUBSCRIPTION_PLANS.values() if feature in plan["features"]]
    return min(candidates, key=lambda plan: plan["priceCOP"]) if candidates else None


def subscription_denial(plan_id: str, path: str, method: str) -> dict | None:
    """Cuerpo de la respuesta 402 o None si el plan permite la petición."""
    plan = plan_record(plan_id)
    feature = feature_for_request(path)
    if feature and feature not in plan["features"]:
        needed = cheapest_plan_with(feature)
        needed_name = needed["name"] if needed else "superior"
        return {
            "detail": f"{FEATURE_LABELS.get(feature, 'Esta función')} está disponible desde el plan {needed_name}.",
            "code": "PLAN_FEATURE_LOCKED", "feature": feature, "requiredPlan": needed["id"] if needed else None,
        }
    if plan_id == NO_PLAN_ID and method not in {"GET", "HEAD"}:
        if path in NO_PLAN_WRITE_ALLOWED_PATHS or path.startswith(NO_PLAN_WRITE_ALLOWED_PREFIXES):
            return None
        return {
            "detail": "Tu negocio no tiene un plan activo. Puedes consultar tu información, pero para registrar operaciones activa un plan (Emprendedor incluye 1 mes gratis).",
            "code": "SUBSCRIPTION_REQUIRED",
        }
    return None
