import json
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.core.context import current_business_id, current_identity
from backend.core.db import connection, timestamp_iso
from backend.services.template_requests import RATES, estimate

router = APIRouter()


class TemplateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    key: UUID
    company: str = Field(min_length=2, max_length=120)
    idea: str = Field(min_length=20, max_length=3000)
    phone: str = Field(default="", max_length=30)
    options: list[str] = Field(max_length=len(RATES["options"]))


def owner():
    identity = current_identity()
    if identity["role"] != "owner":
        raise HTTPException(403, "Solo el propietario puede solicitar una plantilla.")
    return identity


def receipt(row):
    return {"id": row["id"], "minimum": row["total_min"], "maximum": row["total_max"]}


@router.get("/api/template-requests")
def rates():
    """Tarifas y, si la hay, la solicitud del negocio que el equipo no ha atendido."""
    owner()
    with connection() as conn:
        row = conn.execute("SELECT * FROM template_requests WHERE business_id=? AND attended_at IS NULL", (current_business_id(),)).fetchone()
    return {**RATES, "pending": receipt(row) if row else None}


@router.post("/api/template-requests", status_code=201)
def submit(payload: TemplateRequest):
    identity = owner()
    options = RATES["options"]
    if len(set(payload.options)) != len(payload.options) or any(k not in options for k in payload.options):
        raise HTTPException(422, "Revisa las funciones seleccionadas.")
    low, high = estimate(payload.options)
    selections = ", ".join(options[k]["label"] for k in sorted(payload.options)) or "Solo diseño base"
    body = (f"Empresa: {payload.company}\nPropietario: {identity['name']}\n"
            f"Correo: {identity['email']}\nTeléfono: {payload.phone or 'Sin indicar'}\n"
            f"Funciones: {selections}\nIdea y procesos:\n{payload.idea}")
    with connection() as conn:
        conn.execute("""INSERT INTO template_requests
            (id, owner_id, business_id, request_key, body, total_min, total_max)
            VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""",
            (str(uuid4()), identity["id"], current_business_id(), str(payload.key), body, low, high))
        row = conn.execute("SELECT * FROM template_requests WHERE owner_id=? AND request_key=?",
                           (identity["id"], str(payload.key))).fetchone()
    if row is None:
        raise HTTPException(409, "Ya tienes una solicitud en revisión. Te contactaremos pronto.")
    if row["body"] != body:
        raise HTTPException(409, "La referencia ya corresponde a otra solicitud.")
    return receipt(row)


@router.get("/api/platform/template-requests")
def platform_requests():
    with connection() as conn:
        rows = conn.execute("SELECT * FROM template_requests WHERE attended_at IS NULL ORDER BY created_at LIMIT 200").fetchall()
    return [{**receipt(row), "body": row["body"], "createdAt": timestamp_iso(row["created_at"])} for row in rows]


@router.post("/api/platform/template-requests/{request_id}/attended")
def attend_request(request_id: str):
    with connection() as conn:
        row = conn.execute("UPDATE template_requests SET attended_at=CURRENT_TIMESTAMP WHERE id=? AND attended_at IS NULL RETURNING business_id", (request_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "La solicitud no existe o ya fue atendida.")
        conn.execute("INSERT INTO platform_audit (actor_id,action,entity_id,details) VALUES (?,?,?,?)",
                     (current_identity()["id"], "template_request_attended", request_id, json.dumps({"businessId": row["business_id"]})))
    return {"id": request_id}
