from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.models.vetting import VettingRequest

router = APIRouter(prefix="/history")
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def vetting_history(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    vettings = db.query(VettingRequest).order_by(
        VettingRequest.created_at.desc()
    ).all()

    return templates.TemplateResponse("history.html", {
        "request": request,
        "user": user,
        "vettings": vettings,
    })
