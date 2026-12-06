"""Correos de la suscripción: se encolan en la misma transacción y se envían aparte por SMTP.

Sin MANAGER_STOCK_SMTP_HOST no se encola nada: la app sigue mostrando los avisos en pantalla.
"""
from __future__ import annotations

import logging
import smtplib
import sqlite3
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from zoneinfo import ZoneInfo

from backend.core import config
from backend.core.db import connection

logger = logging.getLogger("manager_stock.billing_emails")
MAX_ATTEMPTS = 5

# {plan}, {amount} y {until} se reemplazan con datos del servidor.
MESSAGES = {
    "payment_approved": ("Recibimos tu pago", "Recibimos tu pago de {amount} por el plan {plan}.\nTu plan está pago hasta el {until}."),
    "trial_started": ("Empezó tu mes gratis", "Ya puedes usar el plan {plan}. El {until} se hará el primer cobro de {amount}.\nSi no quieres seguir, cancela antes de esa fecha y no se te cobra."),
    "trial_ending": ("Tu mes gratis está por terminar", "Tu mes gratis del plan {plan} termina el {until}. Ese día se cobrarán {amount} a tu tarjeta.\nSi no quieres seguir, cancela antes."),
    "expiring": ("Tu plan está por vencer", "Tu plan {plan} vence el {until} y no se renueva solo. Paga el siguiente mes para seguir trabajando sin interrupciones."),
    "payment_failed": ("No pudimos cobrar tu plan", "Tu banco rechazó el cobro del plan {plan}. Cambia la tarjeta o revisa el cupo para no perder el servicio."),
    "cancelled": ("Cancelaste la renovación", "No se harán más cobros automáticos del plan {plan}. Puedes usarlo hasta el {until}."),
    "refunded": ("Te devolvimos un pago", "Reembolsamos {amount} del plan {plan}. El tiempo en que lo verás depende de tu banco o medio de pago."),
    "charged_back": ("Desconocieron un pago", "Tu banco nos informó que desconociste el pago de {amount} del plan {plan}, así que ese mes ya no está activo.\nSi fue un error, escríbenos desde Soporte."),
}


def queue_billing_email(conn: sqlite3.Connection, business_id: str, kind: str, key: str, *, plan: str = "", amount: int | None = None,
                        until: datetime | None = None) -> None:
    if not config.SMTP_HOST:
        return
    owner = conn.execute("SELECT email FROM auth_users WHERE business_id=? AND role='owner' AND active=1 ORDER BY created_at LIMIT 1", (business_id,)).fetchone()
    if not owner:
        return
    subject, text = MESSAGES[kind]
    day = until.astimezone(ZoneInfo("America/Bogota")).strftime("%d/%m/%Y") if until else ""
    body = text.format(plan=plan, amount=f"${amount or 0:,.0f}".replace(",", "."), until=day)
    body += f"\n\nAdministra tu suscripción: {config.PUBLIC_APP_URL}/subscription\n\nManager Stock\n"
    conn.execute("INSERT INTO billing_emails (dedupe_key,business_id,recipient,subject,body,created_at) VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                 (f"{kind}:{business_id}:{key}", business_id, owner["email"], f"{subject} · Manager Stock", body, datetime.now(timezone.utc).isoformat(timespec="seconds")))


def _smtp() -> smtplib.SMTP:
    context = ssl.create_default_context()
    if config.SMTP_PORT == 465:
        server: smtplib.SMTP = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, timeout=15, context=context)
    else:
        server = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15)
        server.starttls(context=context)
    if config.SMTP_USER:
        server.login(config.SMTP_USER, config.SMTP_PASSWORD)
    return server


def send_pending_emails() -> None:
    if not config.SMTP_HOST:
        return
    recent = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(timespec="seconds")
    with connection() as conn:
        rows = conn.execute("SELECT * FROM billing_emails WHERE sent_at IS NULL AND attempts<? AND created_at>? ORDER BY created_at LIMIT 50", (MAX_ATTEMPTS, recent)).fetchall()
    if not rows:
        return
    with _smtp() as server:
        for row in rows:
            message = EmailMessage()
            message["Subject"], message["From"], message["To"] = row["subject"], config.SMTP_FROM, row["recipient"]
            message.set_content(row["body"])
            with connection() as conn:
                # Se cuenta el intento antes de enviar: si el proceso muere, no queda en un ciclo infinito.
                conn.execute("UPDATE billing_emails SET attempts=attempts+1 WHERE dedupe_key=?", (row["dedupe_key"],))
                try:
                    server.send_message(message)
                except smtplib.SMTPResponseException as exc:
                    logger.warning("No se pudo enviar un correo de suscripción (%s)", exc.smtp_code)
                    continue
                except smtplib.SMTPRecipientsRefused:
                    logger.warning("El servidor de correo rechazó al destinatario del negocio %s", row["business_id"])
                    continue
                conn.execute("UPDATE billing_emails SET sent_at=? WHERE dedupe_key=?", (datetime.now(timezone.utc).isoformat(timespec="seconds"), row["dedupe_key"]))
