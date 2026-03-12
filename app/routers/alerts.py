from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.alert import MonitoringAlert
from app.services.monitoring import get_alert_stats, mark_alert_read, resolve_alert

router = APIRouter(prefix="/alerts")
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def alerts_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    alerts = db.query(MonitoringAlert).order_by(
        MonitoringAlert.created_at.desc()
    ).all()
    stats = get_alert_stats(db)

    return templates.TemplateResponse("alerts.html", {
        "request": request,
        "user": user,
        "alerts": alerts,
        "stats": stats,
    })


@router.post("/resolve/{alert_id}")
async def resolve_alert_route(
    request: Request,
    alert_id: int,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    resolve_alert(db, alert_id, user.id)
    return RedirectResponse(url="/alerts/", status_code=303)


@router.post("/read/{alert_id}")
async def mark_alert_read_route(
    request: Request,
    alert_id: int,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    mark_alert_read(db, alert_id)
    return RedirectResponse(url="/alerts/", status_code=303)
