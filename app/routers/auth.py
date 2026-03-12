from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import bcrypt as _bcrypt
from itsdangerous import URLSafeSerializer
from datetime import datetime


def hash_password(password: str) -> str:
    return _bcrypt.hashpw(password.encode("utf-8"), _bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    return _bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

from app.database import get_db
from app.models.user import User
from app.config import SECRET_KEY

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
serializer = URLSafeSerializer(SECRET_KEY)


def get_current_user(request: Request, db: Session):
    """Get the current logged-in user from session cookie."""
    session_token = request.cookies.get("vetting_session")
    if not session_token:
        return None
    try:
        user_id = serializer.loads(session_token)
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception:
        return None


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "error": None})


@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid username or password"},
        )

    user.last_login = datetime.utcnow()
    db.commit()

    token = serializer.dumps(user.id)
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie("vetting_session", token, httponly=True, max_age=86400)
    return response


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("vetting_session")
    return response
