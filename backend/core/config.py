from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # raíz del repositorio (backend/core/config.py)


DB_PATH = Path(os.getenv("MANAGER_STOCK_DB", str(ROOT / "backend" / "data" / "manager_stock.db")))
# Uploaded files live next to the database, so tests and backups follow MANAGER_STOCK_DB.
UPLOADS_DIR = DB_PATH.parent / "uploads"
# Producción: postgresql://usuario:clave@servidor/base. Vacío = SQLite en DB_PATH (pruebas y desarrollo local).
DATABASE_URL = os.getenv("MANAGER_STOCK_DATABASE_URL", "").strip()
USES_POSTGRES = DATABASE_URL.startswith(("postgres://", "postgresql://"))


SCHEMA_PATH = ROOT / "database" / "schema.sql"


BUSINESS_ID = os.getenv("MANAGER_STOCK_BUSINESS_ID", "negocio-demo")


BUSINESS_NAME = os.getenv("MANAGER_STOCK_BUSINESS_NAME", "Mi negocio de comidas")


CURRENCY = "COP"


DEFAULT_TAX_RATE = 0.19


# --- Planes de suscripción ----------------------------------------------------
# No hay plan gratis: un negocio sin plan vigente queda en "Sin plan" (solo lectura).
# El plan más barato (Emprendedor) incluye 1 mes de prueba gratis, una sola vez
# por negocio y por cuenta de Mercado Pago.
#
# "features" son las funciones que el backend habilita por plan (ver PLAN_FEATURE_ROUTES
# en backend/core/plans.py). Cada plan incluye todo lo del plan anterior.
CORE_FEATURES = ("pos", "inventory", "catalog", "customers", "suppliers", "cash", "reports_basic")
BUSINESS_FEATURES = CORE_FEATURES + ("custom_roles", "product_import", "purchasing")
ENTERPRISE_FEATURES = BUSINESS_FEATURES + ("transfers", "inventory_counts", "audit_log", "priority_support")

# Estado sin plan: se puede consultar la información y gestionar la suscripción, pero
# no registrar operaciones. Nunca se puede "solicitar" ni pagar.
NO_PLAN_ID = "none"
NO_PLAN = {"id": NO_PLAN_ID, "name": "Sin plan", "priceCOP": 0, "maxUsers": 1, "maxProducts": 0,
           "trialDays": 0, "features": [], "selectable": False}

SUBSCRIPTION_PLANS = {
    "entrepreneur": {"id": "entrepreneur", "name": "Emprendedor", "priceCOP": 39900, "maxUsers": 3, "maxProducts": 1000,
                     "trialDays": 30, "features": list(CORE_FEATURES), "selectable": True},
    "business": {"id": "business", "name": "Negocio", "priceCOP": 79900, "maxUsers": 10, "maxProducts": 5000,
                 "trialDays": 0, "features": list(BUSINESS_FEATURES), "selectable": True},
    "enterprise": {"id": "enterprise", "name": "Empresarial", "priceCOP": 149900, "maxUsers": 25, "maxProducts": 20000,
                   "trialDays": 0, "features": list(ENTERPRISE_FEATURES), "selectable": True},
}
PAID_PLAN_IDS = tuple(SUBSCRIPTION_PLANS)


# --- Mercado Pago -------------------------------------------------------------
# Todo se configura con variables de entorno del proceso de uvicorn; NUNCA en el
# código ni en variables VITE_ (quedarían visibles en el navegador).
#
# Links de suscripción: el link que entrega Mercado Pago al crear cada plan
# (https://www.mercadopago.com.co/subscriptions/checkout?preapproval_plan_id=...).
# El preapproval_plan_id se extrae del link y se usa para verificar que cada pago
# corresponde al plan correcto. Solo se aceptan dominios de Mercado Pago.
#   "entrepreneur"          -> Emprendedor CON 1 mes de prueba gratis (primer suscripción)
#   "entrepreneur_no_trial" -> Emprendedor SIN prueba (negocios que ya la usaron)
SUBSCRIPTION_PAYMENT_LINKS = {
    "entrepreneur": os.getenv("MANAGER_STOCK_PAYMENT_LINK_ENTREPRENEUR", ""),
    "entrepreneur_no_trial": os.getenv("MANAGER_STOCK_PAYMENT_LINK_ENTREPRENEUR_NO_TRIAL", ""),
    "business": os.getenv("MANAGER_STOCK_PAYMENT_LINK_BUSINESS", ""),
    "enterprise": os.getenv("MANAGER_STOCK_PAYMENT_LINK_ENTERPRISE", ""),
}
# Access token de PRODUCCIÓN (APP_USR-...) de la aplicación de Mercado Pago. Solo
# lo usa el backend para consultar suscripciones y pagos y cancelar la anterior
# al cambiar de plan. Nunca se envía al navegador ni se escribe en logs.
MERCADOPAGO_ACCESS_TOKEN = os.getenv("MERCADOPAGO_ACCESS_TOKEN", "").strip()
# Clave secreta de la sección Webhooks de la aplicación: valida la cabecera x-signature.
# Sin ella el webhook responde 503 (falla cerrado) y la activación queda manual.
MERCADOPAGO_WEBHOOK_SECRET = os.getenv("MERCADOPAGO_WEBHOOK_SECRET", "").strip()
# Public Key (APP_USR-... o TEST-...): es pública por diseño; la usa el formulario de pago
# incrustado (Checkout Bricks) en el navegador. Se entrega por la API, no se compila en la web.
MERCADOPAGO_PUBLIC_KEY = os.getenv("MERCADOPAGO_PUBLIC_KEY", "").strip()
# URL pública HTTPS de la app (p. ej. https://app.managerstock.co): retorno de PSE y de la suscripción.
# En Render se toma sola de RENDER_EXTERNAL_URL (https://<servicio>.onrender.com).
PUBLIC_APP_URL = (os.getenv("MANAGER_STOCK_PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
# Correos de la suscripción (opcional). Puerto 465 = SSL; cualquier otro usa STARTTLS.
SMTP_HOST = os.getenv("MANAGER_STOCK_SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("MANAGER_STOCK_SMTP_PORT", "").strip() or 587)
SMTP_USER = os.getenv("MANAGER_STOCK_SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("MANAGER_STOCK_SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("MANAGER_STOCK_SMTP_FROM", "").strip() or SMTP_USER
MERCADOPAGO_API_BASE = "https://api.mercadopago.com"
MERCADOPAGO_ALLOWED_LINK_HOSTS = frozenset({
    "www.mercadopago.com.co", "mercadopago.com.co", "www.mercadopago.com", "mercadopago.com",
})


DEFAULT_CATEGORY_PRESETS: dict[str, list[str]] = {
    "retail": ["Bebidas", "Alimentos", "Aseo", "Accesorios", "Tecnología", "Ropa", "Otros"],
    "food": ["Comidas rápidas", "Hamburguesas", "Salchipapas", "Empanadas", "Almuerzos", "Bebidas", "Postres", "Adicionales", "Otros"],
    "hotel": ["Minibar", "Bebidas", "Artículos de aseo", "Productos complementarios", "Otros"],
    "warehouse": ["Materias primas", "Mercancía", "Empaques", "Herramientas", "Repuestos", "Otros"],
    "services": ["Servicios principales", "Servicios complementarios", "Productos relacionados", "Otros"],
}


DISCRETE_UNITS = {"unidad", "porcion", "porción", "paquete", "tajada", "caja", "pieza", "par", "botella", "lata", "servicio"}


# --- CORS -------------------------------------------------------------------
# Siempre se permite loopback (127.0.0.1 / localhost / [::1]) en cualquier
# puerto: lo usan Vite (5173/4173) y la app de escritorio, que sirve el
# frontend en un puerto aleatorio de 127.0.0.1. Solo procesos del mismo equipo
# pueden usar esos orígenes.
_LOOPBACK_ORIGIN = r"http://(127\.0\.0\.1|localhost|\[::1\])(:[0-9]{1,5})?"
# Redes privadas (192.168.x.x, 10.x.x.x, 172.16-31.x.x): solo si se activa
# MANAGER_STOCK_ALLOW_LAN=1, para probar desde el celular en la misma red.
_PRIVATE_LAN_ORIGIN = (
    r"http://(192\.168\.[0-9]{1,3}\.[0-9]{1,3}"
    r"|10\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}"
    r"|172\.(1[6-9]|2[0-9]|3[01])\.[0-9]{1,3}\.[0-9]{1,3})(:[0-9]{1,5})?"
)
CORS_ALLOW_LAN = os.getenv("MANAGER_STOCK_ALLOW_LAN", "").strip().lower() in {"1", "true", "yes", "si", "sí"}
CORS_ORIGIN_REGEX = "^(" + _LOOPBACK_ORIGIN + ("|" + _PRIVATE_LAN_ORIGIN if CORS_ALLOW_LAN else "") + ")$"
# Orígenes adicionales exactos, separados por coma (p. ej. un dominio propio).
CORS_EXTRA_ORIGINS = [o.strip().rstrip("/") for o in os.getenv("MANAGER_STOCK_CORS_ORIGINS", "").split(",") if o.strip()]
