from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.supplier import Supplier
from app.models.vetting import VettingRequest, VettingResult
from app.services.supplier_vetting import run_supplier_vetting

router = APIRouter(prefix="/suppliers")
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def suppliers_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    suppliers = db.query(Supplier).order_by(Supplier.updated_at.desc()).all()
    return templates.TemplateResponse("suppliers.html", {
        "request": request,
        "user": user,
        "suppliers": suppliers,
    })


@router.get("/vet", response_class=HTMLResponse)
async def vet_supplier_form(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    return templates.TemplateResponse("supplier_vetting.html", {
        "request": request,
        "user": user,
        "result": None,
        "error": None,
    })


@router.post("/vet", response_class=HTMLResponse)
async def vet_supplier(
    request: Request,
    registration_number: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    try:
        vetting_result = run_supplier_vetting(db, registration_number.strip(), user.id)
        return RedirectResponse(
            url=f"/suppliers/results/{vetting_result.id}",
            status_code=303,
        )
    except Exception as e:
        return templates.TemplateResponse("supplier_vetting.html", {
            "request": request,
            "user": user,
            "result": None,
            "error": str(e),
        })


@router.get("/results/{vetting_id}", response_class=HTMLResponse)
async def vetting_results(
    request: Request,
    vetting_id: int,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    vetting = db.query(VettingRequest).filter(VettingRequest.id == vetting_id).first()
    if not vetting:
        return RedirectResponse(url="/suppliers", status_code=302)

    results = db.query(VettingResult).filter(
        VettingResult.vetting_request_id == vetting_id
    ).all()

    supplier = vetting.supplier

    return templates.TemplateResponse("vetting_results.html", {
        "request": request,
        "user": user,
        "vetting": vetting,
        "results": results,
        "supplier": supplier,
        "entity_type": "supplier",
    })
