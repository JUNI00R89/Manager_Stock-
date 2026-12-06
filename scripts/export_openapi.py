"""Escribe docs/api/openapi.json con el contrato que FastAPI genera desde el código.

El contrato sale de las rutas y los modelos de backend/, así que coincide con la implementación.
Vuelve a correrlo tras cambiar una ruta o un modelo:

    python scripts/export_openapi.py          # escribe el archivo
    python scripts/export_openapi.py --check  # falla si el archivo quedó desactualizado
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "docs" / "api" / "openapi.json"
sys.path.insert(0, str(ROOT))


def render() -> str:
    from backend.main import app

    return json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    content = render()
    if "--check" in sys.argv[1:]:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != content:
            print(f"{TARGET.relative_to(ROOT).as_posix()} está desactualizado: corre python scripts/export_openapi.py")
            return 1
        print(f"{TARGET.relative_to(ROOT).as_posix()} al día")
        return 0
    TARGET.write_text(content, encoding="utf-8", newline="\n")
    print(f"Escrito {TARGET.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
