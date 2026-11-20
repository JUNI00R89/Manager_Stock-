from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.core.context import current_business_id, current_identity
from backend.core.db import connection
from backend.services.template_requests import RATES, estimate

router = APIRouter(prefix="/api/template-requests")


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


@router.get("/rates")
def rates():
    owner()
    return RATES


@router.post("", status_code=201)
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
            VALUES (?,?,?,?,?,?,?) ON CONFLICT(owner_id,request_key) DO NOTHING""",
            (str(uuid4()), identity["id"], current_business_id(), str(payload.key), body, low, high))
        row = conn.execute("SELECT * FROM template_requests WHERE owner_id=? AND request_key=?",
                           (identity["id"], str(payload.key))).fetchone()
    if row["body"] != body:
        raise HTTPException(409, "La referencia ya corresponde a otra solicitud.")
    return {"id": row["id"], "minimum": row["total_min"], "maximum": row["total_max"]}
