import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

from backend.core.db import connection

# Rangos iniciales de desarrollo en COP. Una sola tabla alimenta el formulario y el servidor.
RATES = {
    "base": {"minimum": 350000, "maximum": 550000},
    "options": {
        "inventory": {"label": "Inventario con campos propios", "minimum": 150000, "maximum": 300000},
        "reports": {"label": "Reportes personalizados", "minimum": 120000, "maximum": 250000},
        "workflow": {"label": "Flujo de trabajo y aprobaciones", "minimum": 200000, "maximum": 450000},
        "integration": {"label": "Integración con otro sistema", "minimum": 350000, "maximum": 800000},
    },
}


def estimate(keys):
    items = [RATES["base"], *(RATES["options"][key] for key in keys)]
    return tuple(sum(item[field] for item in items) for field in ("minimum", "maximum"))


def deliver_pending():
    """Avisa al buzón comercial. Es opcional: el SUPERADMIN siempre ve las solicitudes en la plataforma."""
    host = os.getenv("MANAGER_STOCK_SMTP_HOST")
    user = os.getenv("MANAGER_STOCK_SMTP_USER")
    sender = os.getenv("MANAGER_STOCK_SMTP_FROM") or user
    recipient = os.getenv("MANAGER_STOCK_TEMPLATE_REQUESTS_TO")
    if not all((host, sender, recipient)):
        return
    for _ in range(5):
        with connection() as conn:
            # Reserva atómica; al reiniciar se recuperan reservas vencidas.
            row = conn.execute("""UPDATE template_requests SET next_attempt=datetime('now','+5 minutes')
                WHERE id=(SELECT id FROM template_requests WHERE sent_at IS NULL AND attended_at IS NULL
                AND next_attempt<=CURRENT_TIMESTAMP ORDER BY next_attempt,created_at LIMIT 1)
                RETURNING *""").fetchone()
        if row is None:
            return
        try:
            message = EmailMessage()
            message["From"], message["To"] = sender, recipient
            message["Subject"] = f"Plantilla a medida · {row['id']}"
            message["Message-ID"] = f"<template-{row['id']}@manager-stock>"
            total = f"{row['total_min']:,} a {row['total_max']:,} COP".replace(",", ".")
            message.set_content(f"{row['body']}\nEstimado de desarrollo: {total}")
            port, context = int(os.getenv("MANAGER_STOCK_SMTP_PORT") or 587), ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, timeout=10, context=context) if port == 465 else smtplib.SMTP(host, port, timeout=10) as smtp:
                if port != 465:
                    smtp.starttls(context=context)
                if user:
                    smtp.login(user, os.environ["MANAGER_STOCK_SMTP_PASSWORD"])
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException, KeyError, ValueError):
            logging.getLogger(__name__).warning("Envío de plantilla pendiente: %s", row["id"])
            continue
        with connection() as conn:
            conn.execute("UPDATE template_requests SET sent_at=CURRENT_TIMESTAMP WHERE id=?", (row["id"],))
