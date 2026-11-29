"""Servir el frontend compilado y cabeceras de seguridad para el despliegue público."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

FRONTEND_DIST = os.getenv("MANAGER_STOCK_FRONTEND_DIST", "").strip()

# Cabeceras que no dependen del contenido. No se fija CSP porque los formularios de
# Mercado Pago (Checkout Bricks) cargan scripts y marcos de varios dominios suyos.
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(self), microphone=(), geolocation=(), payment=(self)",
}


async def security_headers(request: Request, call_next):
    response = await call_next(request)
    for name, value in _SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    forwarded_proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    if forwarded_proto == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


def mount_frontend(app: FastAPI) -> None:
    if not FRONTEND_DIST:
        return
    dist = Path(FRONTEND_DIST).resolve()
    index = dist / "index.html"
    if not index.is_file():
        raise RuntimeError(f"MANAGER_STOCK_FRONTEND_DIST no contiene index.html: {dist}")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith(("api/", "uploads/")) or full_path in {"api", "uploads"}:
            return JSONResponse(status_code=404, content={"detail": "No encontrado."})
        candidate = (dist / full_path).resolve()
        # Nunca se sirve nada fuera de dist (evita ../ y enlaces simbólicos).
        if full_path and candidate.is_file() and candidate.is_relative_to(dist):
            cache = "public, max-age=31536000, immutable" if full_path.startswith("assets/") else "no-cache"
            return FileResponse(candidate, headers={"Cache-Control": cache})
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
