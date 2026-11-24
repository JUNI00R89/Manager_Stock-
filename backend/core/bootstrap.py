"""Creación del primer SUPERADMIN desde variables de entorno.

Pensado para plataformas sin consola (p. ej. Render gratis, donde además la base se
borra al reiniciar): si NO existe ningún SUPERADMIN y están definidas
MANAGER_STOCK_SUPERADMIN_EMAIL y MANAGER_STOCK_SUPERADMIN_PASSWORD, se crea al arrancar.
Si ya hay uno, no hace nada (no cambia contraseñas ni crea otro).
"""
from __future__ import annotations

import logging
import os
import secrets

from backend.core.db import connection
from backend.core.security import hash_password

logger = logging.getLogger("manager_stock")


def bootstrap_superadmin() -> bool:
    email = os.getenv("MANAGER_STOCK_SUPERADMIN_EMAIL", "").strip().lower()
    password = os.getenv("MANAGER_STOCK_SUPERADMIN_PASSWORD", "")
    if not email or not password:
        return False
    if "@" not in email or len(password) < 12:
        logger.error("SUPERADMIN no creado: revisa el correo y usa una contraseña de al menos 12 caracteres.")
        return False
    name = os.getenv("MANAGER_STOCK_SUPERADMIN_NAME", "Administrador de plataforma").strip() or "Administrador de plataforma"
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            if conn.execute("SELECT 1 FROM auth_users WHERE role='superadmin' LIMIT 1").fetchone():
                conn.rollback()
                return False
            if conn.execute("SELECT 1 FROM auth_users WHERE email=?", (email,)).fetchone():
                conn.rollback()
                logger.error("SUPERADMIN no creado: ese correo ya pertenece a otra cuenta.")
                return False
            conn.execute(
                "INSERT INTO auth_users (id,business_id,full_name,email,password_hash,role,active) VALUES (?,NULL,?,?,?,'superadmin',1)",
                ("SA-" + secrets.token_hex(8).upper(), name[:120], email, hash_password(password)),
            )
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
    logger.warning("SUPERADMIN inicial creado desde variables de entorno para %s", email)
    return True
