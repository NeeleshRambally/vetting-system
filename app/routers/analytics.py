"""
Analytics Router.
Provides a dedicated data analytics page for conflict of interest analysis,
cross-referencing, filtering, and trend views.
"""

from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.supplier import Supplier, Director
from app.models.employee import Employee, EmployeeCompany
from app.models.vetting import VettingRequest, VettingResult
from app.models.alert import MonitoringAlert

router = APIRouter(prefix="/analytics")
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def analytics_page(
    request: Request,
    risk_filter: str = Query("all", alias="risk"),
    type_filter: str = Query("all", alias="type"),
    days: int = Query(90, alias="days"),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    cutoff = datetime.utcnow() - timedelta(days=days)

    # --- Overall Stats ---
    total_suppliers = db.query(Supplier).count()
    total_employees = db.query(Employee).count()
    total_vettings = db.query(VettingRequest).filter(
        VettingRequest.status == "completed"
    ).count()
    total_alerts = db.query(MonitoringAlert).count()
    unresolved_alerts = db.query(MonitoringAlert).filter(
        MonitoringAlert.is_resolved == False
    ).count()

    # --- Risk Distribution ---
    supplier_risk = {
        "GREEN": db.query(Supplier).filter(Supplier.risk_level == "GREEN").count(),
        "AMBER": db.query(Supplier).filter(Supplier.risk_level == "AMBER").count(),
        "RED": db.query(Supplier).filter(Supplier.risk_level == "RED").count(),
    }
    employee_risk = {
        "GREEN": db.query(Employee).filter(Employee.risk_level == "GREEN").count(),
        "AMBER": db.query(Employee).filter(Employee.risk_level == "AMBER").count(),
        "RED": db.query(Employee).filter(Employee.risk_level == "RED").count(),
    }

    # --- Vettings in date range (for trend) ---
    vettings_query = db.query(VettingRequest).filter(
        VettingRequest.status == "completed",
        VettingRequest.created_at >= cutoff,
    )
    if type_filter != "all":
        vettings_query = vettings_query.filter(VettingRequest.request_type == type_filter)
    if risk_filter != "all":
        vettings_query = vettings_query.filter(VettingRequest.risk_level == risk_filter)

    filtered_vettings = vettings_query.order_by(VettingRequest.created_at.desc()).all()

    # --- CAAT Score Distribution ---
    avg_caat = 0
    caat_buckets = {"0-39 (RED)": 0, "40-69 (AMBER)": 0, "70-100 (GREEN)": 0}
    all_completed = db.query(VettingRequest).filter(
        VettingRequest.status == "completed",
        VettingRequest.caat_score != None,
    ).all()
    if all_completed:
        scores = [v.caat_score for v in all_completed]
        avg_caat = round(sum(scores) / len(scores), 1)
        for s in scores:
            if s <= 39:
                caat_buckets["0-39 (RED)"] += 1
            elif s <= 69:
                caat_buckets["40-69 (AMBER)"] += 1
            else:
                caat_buckets["70-100 (GREEN)"] += 1

    # --- Cross-Reference: Directors who are state employees ---
    state_employee_directors = db.query(Director).filter(
        Director.is_state_employee == True
    ).all()

    # --- Cross-Reference: Directors with spouse state employment ---
    spouse_conflict_directors = db.query(Director).filter(
        Director.spouse_is_state_employee == True
    ).all()

    # --- Cross-Reference: Employees with active directorships ---
    employee_directorships = db.query(EmployeeCompany).filter(
        EmployeeCompany.director_status == "Active",
        EmployeeCompany.company_status == "In Business",
    ).all()

    # --- Blacklisted suppliers ---
    blacklisted_suppliers = db.query(Supplier).filter(
        Supplier.is_blacklisted == True
    ).all()

    # --- Directors with judgments ---
    directors_with_judgments = db.query(Director).filter(
        Director.has_judgments == True
    ).all()

    # --- Alert breakdown by type ---
    alert_types = {}
    alerts_raw = db.query(
        MonitoringAlert.alert_type, func.count(MonitoringAlert.id)
    ).group_by(MonitoringAlert.alert_type).all()
    for atype, count in alerts_raw:
        alert_types[atype] = count

    # --- Recent high-severity alerts ---
    critical_alerts = db.query(MonitoringAlert).filter(
        MonitoringAlert.severity.in_(["CRITICAL", "HIGH"]),
        MonitoringAlert.is_resolved == False,
    ).order_by(MonitoringAlert.created_at.desc()).limit(10).all()

    return templates.TemplateResponse("analytics.html", {
        "request": request,
        "user": user,
        # Filters
        "risk_filter": risk_filter,
        "type_filter": type_filter,
        "days": days,
        # Stats
        "total_suppliers": total_suppliers,
        "total_employees": total_employees,
        "total_vettings": total_vettings,
        "total_alerts": total_alerts,
        "unresolved_alerts": unresolved_alerts,
        "avg_caat": avg_caat,
        # Risk distribution
        "supplier_risk": supplier_risk,
        "employee_risk": employee_risk,
        # CAAT
        "caat_buckets": caat_buckets,
        # Filtered vettings
        "filtered_vettings": filtered_vettings,
        # Cross-references
        "state_employee_directors": state_employee_directors,
        "spouse_conflict_directors": spouse_conflict_directors,
        "employee_directorships": employee_directorships,
        "blacklisted_suppliers": blacklisted_suppliers,
        "directors_with_judgments": directors_with_judgments,
        # Alerts
        "alert_types": alert_types,
        "critical_alerts": critical_alerts,
    })
