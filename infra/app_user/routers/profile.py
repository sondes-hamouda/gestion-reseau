from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from utils.db import get_db
from utils.security import get_current_user_from_cookie
from models.user import User

router = APIRouter()
templates = Jinja2Templates(directory="templates")


# ------------------------
# GET: Affichage du profil
# ------------------------
@router.get("/profile")
async def profile_view(request: Request, db: Session = Depends(get_db)):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse(url="/auth/login")

    return templates.TemplateResponse(
        "profile.html",
        {"request": request, "user": current_user}
    )


# ------------------------
# GET: Redirection pour éviter "Method Not Allowed"
# ------------------------
@router.get("/profile/update")
async def redirect_profile_update():
    return RedirectResponse(url="/profile")


# ------------------------
# POST: Mise à jour du profil
# ------------------------
@router.post("/profile/update")
async def update_profile(
    request: Request,
    prenom: str = Form(...),
    nom: str = Form(...),
    db: Session = Depends(get_db),
):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse(url="/auth/login")

    # Mise à jour des informations
    current_user.prenom = prenom
    current_user.nom = nom
    db.commit()
    db.refresh(current_user)

    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "user": current_user,
            "message": "Profil mis à jour avec succès"
        }
    )

