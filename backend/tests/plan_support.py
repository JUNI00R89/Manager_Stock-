"""Ayuda para pruebas: desde que no existe plan gratis, un negocio recién registrado
queda en solo lectura. Las pruebas que operan un negocio le activan un plan aquí,
directamente en la base temporal de la prueba (nunca mediante la API)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


def activate_all_plans(plan_id: str = "enterprise", days: int = 30) -> None:
    """Activa `plan_id` en todos los negocios que aún no tienen un plan de pago vigente."""
    from backend.main import connection

    expires = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(timespec="seconds")
    with connection() as conn:
        for (business_id,) in conn.execute("SELECT id FROM businesses").fetchall():
            row = conn.execute("SELECT plan_id,status FROM business_subscriptions WHERE business_id=?", (business_id,)).fetchone()
            if row and row["plan_id"] != "none" and row["status"] in ("active", "pending_payment"):
                continue
            conn.execute(
                "INSERT INTO business_subscriptions (business_id,plan_id,status,expires_at) VALUES (?,?, 'active', ?) "
                "ON CONFLICT(business_id) DO UPDATE SET plan_id=excluded.plan_id,status='active',pending_plan_id=NULL,expires_at=excluded.expires_at",
                (business_id, plan_id, expires),
            )
