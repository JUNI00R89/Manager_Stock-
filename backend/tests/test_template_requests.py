"""Prueba el alta desde el onboarding y la recuperación ante un fallo SMTP."""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
with tempfile.TemporaryDirectory() as temp:
    os.environ["MANAGER_STOCK_DB"] = str(Path(temp) / "test.db")
    os.environ.pop("MS_SMTP_HOST", None)
    from fastapi.testclient import TestClient
    from backend.main import app, connection
    from backend.services.template_requests import deliver_pending
    from backend.tests.plan_support import activate_all_plans

    with TestClient(app) as client:
        base = "/api/template-requests"
        assert client.get(base + "/rates").status_code == 401
        account = client.post("/api/auth/register", json={
            "name": "Propietaria", "email": "contacto@example.test", "password": "PruebaSegura123!"
        }).json()
        activate_all_plans()  # sin plan gratis, el negocio nuevo queda en solo lectura (PEN-31)
        headers = {"Authorization": "Bearer " + account["access_token"]}
        rates = client.get(base + "/rates", headers=headers).json()
        data = {"company": "Bodega Sur", "idea": "Quiero gestionar reservas por sucursal.",
                "options": ["reports"], "key": str(uuid4())}
        def post(**changes):
            return client.post(base, headers=headers, json={**data, **changes})

        assert post(minimum=1).status_code == 422
        assert post(options=["other"]).status_code == 422
        assert post(options=["reports", "reports"]).status_code == 422
        result = post()
        assert result.status_code == 201, result.text
        receipt = result.json()
        for bound in ("minimum", "maximum"):
            assert receipt[bound] == rates["base"][bound] + rates["options"]["reports"][bound]
        assert post().json() == receipt
        assert post(company="Otra empresa").status_code == 409

        with patch.dict(os.environ, MS_SMTP_HOST="smtp.example.test", MS_SMTP_FROM="web@example.test",
                        MS_TEMPLATE_REQUESTS_TO="equipo@example.test"), patch("smtplib.SMTP") as smtp:
            session = smtp.return_value.__enter__.return_value
            session.send_message.side_effect = OSError("offline")
            deliver_pending()
            with connection() as conn:
                assert conn.execute("SELECT sent_at FROM template_requests").fetchone()[0] is None
                conn.execute("UPDATE template_requests SET next_attempt=CURRENT_TIMESTAMP")
            session.send_message.side_effect = None
            deliver_pending()
            deliver_pending()
            assert session.send_message.call_count == 2
            message = session.send_message.call_args.args[0]
            assert message["To"] == "equipo@example.test"
            for value in (data["idea"], data["company"], "contacto@example.test", "Reportes", "470,000"):
                assert value in message.get_content()
            with connection() as conn:
                assert conn.execute("SELECT count(*) FROM template_requests WHERE sent_at IS NOT NULL").fetchone()[0] == 1
                conn.execute("UPDATE auth_users SET role='cashier' WHERE id=?", (account["user"]["id"],))
            assert post(key=str(uuid4())).status_code == 403
