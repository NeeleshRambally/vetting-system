from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse, HTMLResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.vetting import VettingRequest, VettingResult
from app.reports.pdf_generator import generate_vetting_report_pdf

router = APIRouter(prefix="/reports")
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def reports_list(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    vettings = db.query(VettingRequest).filter(
        VettingRequest.status == "completed"
    ).order_by(VettingRequest.created_at.desc()).all()

    return templates.TemplateResponse("reports.html", {
        "request": request,
        "user": user,
        "vettings": vettings,
    })


@router.get("/download/{vetting_id}")
async def download_report(
    request: Request,
    vetting_id: int,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    vetting = db.query(VettingRequest).filter(VettingRequest.id == vetting_id).first()
    if not vetting:
        return RedirectResponse(url="/reports/", status_code=302)

    results = db.query(VettingResult).filter(
        VettingResult.vetting_request_id == vetting_id
    ).all()

    entity_name = ""
    if vetting.supplier:
        entity_name = vetting.supplier.company_name
    elif vetting.employee:
        entity_name = vetting.employee.full_name

    try:
        pdf_bytes = generate_vetting_report_pdf(vetting, results, entity_name)
        filename = f"Vetting_Report_{vetting.request_type}_{vetting.id}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        # Fallback: return HTML report if PDF generation fails
        return templates.TemplateResponse("report_view.html", {
            "request": request,
            "user": user,
            "vetting": vetting,
            "results": results,
            "entity_name": entity_name,
            "pdf_error": str(e),
        })
