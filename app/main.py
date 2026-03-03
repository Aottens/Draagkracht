from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import SessionLocal, run_migrations
from app.routers import backup, balance, categories, csv_import, dashboard, period_lines, periods, persons, templates

BASE_DIR = Path(__file__).parent

app = FastAPI(title="Draagkracht Afspraken App")

# Static files en templates
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates_engine = Jinja2Templates(directory=BASE_DIR / "templates")

# API routers
app.include_router(persons.router)
app.include_router(categories.router)
app.include_router(templates.router)
app.include_router(periods.router)
app.include_router(period_lines.router)
app.include_router(csv_import.router)
app.include_router(balance.router)
app.include_router(dashboard.router)
app.include_router(backup.router)


@app.on_event("startup")
def on_startup():
    run_migrations()
    db = SessionLocal()
    try:
        from app.crud.persons import seed_persons
        seed_persons(db)
    finally:
        db.close()


# ── PWA routes ────────────────────────────────────────────────────────────────

@app.get("/service-worker.js", include_in_schema=False)
def service_worker():
    return FileResponse(
        BASE_DIR / "static" / "service-worker.js",
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"},
    )


@app.get("/manifest.json", include_in_schema=False)
def manifest():
    return FileResponse(
        BASE_DIR / "static" / "manifest.json",
        media_type="application/manifest+json",
    )


# ── Pagina routes (Jinja2) ────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
def index():
    return RedirectResponse(url="/periode")


@app.get("/periode", include_in_schema=False)
def periode_redirect(request: Request):
    return templates_engine.TemplateResponse("period_overview.html", {"request": request, "period_id": None})


@app.get("/periode/{period_id}", include_in_schema=False)
def periode_overzicht(period_id: int, request: Request):
    return templates_engine.TemplateResponse("period_overview.html", {"request": request, "period_id": period_id})


@app.get("/templates", include_in_schema=False)
def template_beheer(request: Request):
    return templates_engine.TemplateResponse("templates_mgmt.html", {"request": request})


@app.get("/categorieen", include_in_schema=False)
def categorieen(request: Request):
    return templates_engine.TemplateResponse("categories.html", {"request": request})


@app.get("/instellingen", include_in_schema=False)
def instellingen(request: Request):
    return templates_engine.TemplateResponse("setup.html", {"request": request})


@app.get("/saldo/{period_id}", include_in_schema=False)
def saldo(period_id: int, request: Request):
    return templates_engine.TemplateResponse("balance.html", {"request": request, "period_id": period_id})


@app.get("/dashboard", include_in_schema=False)
def dashboard_pagina(request: Request):
    return templates_engine.TemplateResponse("dashboard.html", {"request": request})


@app.get("/backup", include_in_schema=False)
def backup_pagina(request: Request):
    return templates_engine.TemplateResponse("backup.html", {"request": request})
