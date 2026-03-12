from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.employee import Employee
from app.models.vetting import VettingRequest, VettingResult
from app.services.employee_vetting import run_employee_vetting

router = APIRouter(prefix="/employees")
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def employees_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    employees = db.query(Employee).order_by(Employee.updated_at.desc()).all()
    return templates.TemplateResponse("employees.html", {
        "request": request,
        "user": user,
        "employees": employees,
    })


@router.get("/vet", response_class=HTMLResponse)
async def vet_employee_form(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    return templates.TemplateResponse("employee_vetting.html", {
        "request": request,
        "user": user,
        "result": None,
        "error": None,
    })


@router.post("/vet", response_class=HTMLResponse)
async def vet_employee(
    request: Request,
    id_number: str = Form(...),
    full_name: str = Form(...),
    department: str = Form(""),
    position: str = Form(""),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    try:
        vetting_result = run_employee_vetting(
            db, id_number.strip(), full_name.strip(),
            department.strip(), position.strip(), user.id
        )
        return RedirectResponse(
            url=f"/employees/results/{vetting_result.id}",
            status_code=303,
        )
    except Exception as e:
        return templates.TemplateResponse("employee_vetting.html", {
            "request": request,
            "user": user,
            "result": None,
            "error": str(e),
        })


@router.get("/results/{vetting_id}", response_class=HTMLResponse)
async def employee_vetting_results(
    request: Request,
    vetting_id: int,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    vetting = db.query(VettingRequest).filter(VettingRequest.id == vetting_id).first()
    if not vetting:
        return RedirectResponse(url="/employees", status_code=302)

    results = db.query(VettingResult).filter(
        VettingResult.vetting_request_id == vetting_id
    ).all()

    employee = vetting.employee

    return templates.TemplateResponse("vetting_results.html", {
        "request": request,
        "user": user,
        "vetting": vetting,
        "results": results,
        "supplier": None,
        "employee": employee,
        "entity_type": "employee",
    })
