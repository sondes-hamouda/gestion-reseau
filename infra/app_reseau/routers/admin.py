from fastapi import APIRouter, Depends, HTTPException, Request, status, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from utils.db import get_db
from models.admin import Admin
from schemas.admin import AdminOut

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# --- API JSON : Obtenir tous les admins ---
@router.get("/admins", response_model=List[AdminOut])
def get_admins(db: Session = Depends(get_db)):
    return db.query(Admin).all()

# --- HTML : Liste des admins ---
@router.get("/admins/list", response_class=HTMLResponse)
def list_admins(request: Request, db: Session = Depends(get_db)):
    admins = db.query(Admin).all()
    return templates.TemplateResponse("admin/list.html", {"request": request, "admins": admins})

# --- HTML : Formulaire de création ---
@router.get("/admins/create", response_class=HTMLResponse)
def create_admin_form(request: Request):
    return templates.TemplateResponse("admin/create.html", {"request": request})

# --- Traitement POST de création ---
@router.post("/admins/create", response_class=HTMLResponse)
def create_admin(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    if db.query(Admin).filter(Admin.email == email).first():
        context = {
            "request": request,
            "error": "Cet email est déjà utilisé.",
            "username": username,
            "email": email,
        }
        return templates.TemplateResponse("admin/create.html", context, status_code=400)

    new_admin = Admin(username=username, email=email, password=password)
    try:
        db.add(new_admin)
        db.commit()
        db.refresh(new_admin)
    except IntegrityError:
        db.rollback()
        context = {
            "request": request,
            "error": "Erreur lors de la création de l'administrateur.",
            "username": username,
            "email": email,
        }
        return templates.TemplateResponse("admin/create.html", context, status_code=500)

    return RedirectResponse(url="/admins/list", status_code=status.HTTP_302_FOUND)

# --- HTML : Formulaire d'édition ---
@router.get("/admins/edit/{admin_id}", response_class=HTMLResponse)
def edit_admin(admin_id: int, request: Request, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrateur non trouvé")
    return templates.TemplateResponse("admin/edit.html", {"request": request, "admin": admin})

# --- Traitement POST de mise à jour ---
@router.post("/admins/edit/{admin_id}", response_class=HTMLResponse)
def update_admin(
    admin_id: int,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrateur non trouvé")

    # Vérifier si email est utilisé par un autre admin
    existing = db.query(Admin).filter(Admin.email == email, Admin.id != admin_id).first()
    if existing:
        context = {
            "request": Request,
            "error": "Cet email est déjà utilisé.",
            "admin": admin
        }
        return templates.TemplateResponse("admin/edit.html", context, status_code=400)

    admin.username = username
    admin.email = email
    admin.password = password
    db.commit()
    return RedirectResponse(url="/admins/list", status_code=status.HTTP_302_FOUND)

# --- Suppression ---
@router.get("/admins/delete/{admin_id}")
def delete_admin(admin_id: int, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.id == admin_id).first()
    if not admin:
        raise HTTPException(status_code=404, detail="Administrateur non trouvé")
    db.delete(admin)
    db.commit()
    return RedirectResponse(url="/admins/list", status_code=status.HTTP_302_FOUND)

