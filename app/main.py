"""
SBDM Conflict of Interest Vetting & Monitoring System
Main FastAPI Application Entry Point
"""

import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.database import init_db
from app.routers import (
    auth,
    dashboard,
    suppliers,
    employees,
    alerts,
    reports,
    history,
    about,
    analytics,
)
from app.services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="SBDM Vetting System",
    description="Conflict of Interest Vetting & Monitoring Solution",
    version="1.0.0",
)

# Mount static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include routers
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(suppliers.router)
app.include_router(employees.router)
app.include_router(alerts.router)
app.include_router(reports.router)
app.include_router(history.router)
app.include_router(about.router)
app.include_router(analytics.router)


@app.on_event("startup")
def on_startup():
    init_db()
    # Auto-seed demo data if database is empty (for Railway ephemeral filesystem)
    from seed_data import seed

    seed()
    start_scheduler()


@app.on_event("shutdown")
def on_shutdown():
    stop_scheduler()
