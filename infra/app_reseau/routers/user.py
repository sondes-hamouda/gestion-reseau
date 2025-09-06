from fastapi import APIRouter, Depends, HTTPException, Request, status, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy.exc import IntegrityError
from utils.db import get_db
from utils.email_sender import send_email   # ⬅️ Import pour envoyer les emails
from models.user import User
from schemas.user import UserOut

router = APIRouter(prefix="/users", tags=["Utilisateurs"])
templates = Jinja2Templates(directory="templates")

# Route API - Obtenir tous les utilisateurs (JSON)
@router.get("/", response_model=List[UserOut], status_code=status.HTTP_200_OK)
def get_users(db: Session = Depends(get_db)):
    return db.query(User).all()

# Route Vue HTML - Liste des utilisateurs
@router.get("/list", response_class=HTMLResponse, status_code=status.HTTP_200_OK)
def list_users(request: Request, db: Session = Depends(get_db)):
    users = db.query(User).all()
    return templates.TemplateResponse("user/list.html", {"request": request, "users": users})

# Route Vue HTML - Formulaire d'ajout
@router.get("/create", response_class=HTMLResponse)
def create_user_form(request: Request):
    return templates.TemplateResponse("user/create.html", {"request": request})

# Route - Ajout d'utilisateur (POST)
@router.post("/create", response_class=HTMLResponse)
def create_user(
    request: Request,
    nom: str = Form(...),
    prenom: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    if db.query(User).filter(User.email == email).first():
        context = {
            "request": request,
            "error": "Cette adresse email est déjà utilisée.",
            "nom": nom,
            "prenom": prenom,
            "email": email,
        }
        return templates.TemplateResponse("user/create.html", context, status_code=status.HTTP_400_BAD_REQUEST)

    new_user = User(nom=nom, prenom=prenom, email=email, password=password)
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        context = {
            "request": request,
            "error": "Erreur lors de la création de l'utilisateur.",
            "nom": nom,
            "prenom": prenom,
            "email": email,
        }
        return templates.TemplateResponse("user/create.html", context, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return RedirectResponse(url="/users/list", status_code=status.HTTP_302_FOUND)

# Route Vue HTML - Formulaire de modification
@router.get("/edit/{user_id}", response_class=HTMLResponse)
def edit_user(user_id: int, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur non trouvé")
    return templates.TemplateResponse("user/edit.html", {"request": request, "user": user})

# Route - Modification de l'utilisateur (POST)
@router.post("/edit/{user_id}", response_class=HTMLResponse)
def update_user(
    user_id: int,
    nom: str = Form(...),
    prenom: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur non trouvé")

    user.nom = nom
    user.prenom = prenom
    user.email = email
    user.password = password
    db.commit()
    return RedirectResponse(url="/users/list", status_code=status.HTTP_302_FOUND)

# Route - Suppression d'utilisateur
@router.get("/delete/{user_id}", response_class=RedirectResponse)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur non trouvé")
    db.delete(user)
    db.commit()
    return RedirectResponse(url="/users/list", status_code=status.HTTP_302_FOUND)

# Route Vue HTML - Liste des utilisateurs en attente
@router.get("/pending", response_class=HTMLResponse)
def pending_users(request: Request, db: Session = Depends(get_db)):
    users = db.query(User).filter(User.is_active == False).all()
    return templates.TemplateResponse("user/pending.html", {"request": request, "users": users})

# Route - Approuver un utilisateur
@router.post("/approve/{user_id}")
def approve_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    user.is_active = True
    db.commit()

    # Envoi email d'approbation
    subject = "Votre compte a été approuvé"
    message = f"Bonjour {user.prenom},\n\nVotre inscription a été acceptée. Vous pouvez maintenant vous connecter à notre plateforme.\n\nCordialement,\nL'équipe Admin"
    send_email(user.email, subject, message)

    return RedirectResponse(url="/users/pending", status_code=302)

# Route - Refuser un utilisateur (suppression)
@router.post("/reject/{user_id}")
def reject_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur non trouvé")

    # Envoi email de refus
    subject = "Votre demande a été refusée"
    message = f"Bonjour {user.prenom},\n\nNous sommes désolés, mais votre inscription a été refusée.\n\nCordialement,\nL'équipe Admin"
    send_email(user.email, subject, message)

    db.delete(user)
    db.commit()

    return RedirectResponse(url="/users/pending", status_code=302)

