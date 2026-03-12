from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.supplier import Supplier
from app.models.employee import Employee
from app.models.vetting import VettingRequest
from app.models.alert import MonitoringAlert
from app.services.monitoring import get_alert_stats

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    # Gather stats
    total_suppliers = db.query(Supplier).count()
    total_employees = db.query(Employee).count()
    total_vettings = db.query(VettingRequest).filter(
        VettingRequest.status == "completed"
    ).count()

    # Risk distribution
    green_suppliers = db.query(Supplier).filter(Supplier.risk_level == "GREEN").count()
    amber_suppliers = db.query(Supplier).filter(Supplier.risk_level == "AMBER").count()
    red_suppliers = db.query(Supplier).filter(Supplier.risk_level == "RED").count()

    green_employees = db.query(Employee).filter(Employee.risk_level == "GREEN").count()
    amber_employees = db.query(Employee).filter(Employee.risk_level == "AMBER").count()
    red_employees = db.query(Employee).filter(Employee.risk_level == "RED").count()

    # Alert stats
    alert_stats = get_alert_stats(db)

    # Recent vetting requests
    recent_vettings = db.query(VettingRequest).order_by(
        VettingRequest.created_at.desc()
    ).limit(10).all()

    # Recent alerts
    recent_alerts = db.query(MonitoringAlert).filter(
        MonitoringAlert.is_resolved == False
    ).order_by(MonitoringAlert.created_at.desc()).limit(5).all()

    risk_distribution = {
        "suppliers": {
            "GREEN": green_suppliers,
            "AMBER": amber_suppliers,
            "RED": red_suppliers,
        },
        "employees": {
            "GREEN": green_employees,
            "AMBER": amber_employees,
            "RED": red_employees,
        },
    }

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": user,
        "total_suppliers": total_suppliers,
        "total_employees": total_employees,
        "total_vettings": total_vettings,
        "risk_distribution": risk_distribution,
        "alert_stats": alert_stats,
        "recent_vettings": recent_vettings,
        "recent_alerts": recent_alerts,
    })
