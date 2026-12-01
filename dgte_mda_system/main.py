"""
Punto de entrada de la aplicación FastAPI + Interfaz Gráfica de Usuario.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.api.routes import router as api_router
from app.application.service import DGTEService
from app.persistence.json_orm import JsonORMRepository


def create_app(db_path: str | Path | None = None) -> FastAPI:
    resolved_db = db_path or os.getenv("DGTE_JSON_DB", "data/dgte_state.json")
    repo = JsonORMRepository(db_path=resolved_db)
    service = DGTEService(repository=repo)

    app = FastAPI(
        title="DGTE OO-Method Compiled System",
        version="1.0.0",
        description="Aplicación generada por compilación MDA/OO-Method (Dominio, Aplicación, JSON ORM y GUI).",
    )
    app.state.repository = repo
    app.state.service = service
    app.include_router(api_router)

    gui_file = Path(__file__).resolve().parent / "app" / "ui" / "index.html"

    @app.get("/", response_class=HTMLResponse)
    def gui_home() -> HTMLResponse:
        return HTMLResponse(content=gui_file.read_text(encoding="utf-8"))

    return app


app = create_app()
