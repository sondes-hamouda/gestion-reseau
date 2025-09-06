from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from passlib.context import CryptContext
from jose import jwt
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from utils.db import get_db
from models.user import User

# 🔹 Constantes JWT
SECRET_KEY = "votre_cle_secrete_super_secrete"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# 🔹 Configuration hashage
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# 🔹 Routeur et templates
router = APIRouter(prefix="/auth", tags=["Authentication"])
templates = Jinja2Templates(directory="templates")


# 🔹 Fonctions utilitaires
def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False  # évite UnknownHashError
        

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def authenticate_user(db: Session, email: str, password: str):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return None, "Email ou mot de passe incorrect."
    if not verify_password(password, user.password):
        return None, "Email ou mot de passe incorrect."
    if not user.is_active:
        return None, "Votre compte est en attente de validation par un responsable."
    return user, None


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# 🔹 Pages d’authentification
@router.get("/", response_class=HTMLResponse)
async def get_auth_page(request: Request, msg: str = ""):
    return templates.TemplateResponse("auth/auth.html", {"request": request, "msg": msg})


# 🔹 Connexion
@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user, error_msg = authenticate_user(db, username, password)
    if error_msg:
        return templates.TemplateResponse("auth/auth.html", {"request": request, "msg": error_msg})

    token = create_access_token(data={"sub": user.email})
    response = RedirectResponse(url="/accueil", status_code=303)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        samesite="lax"
    )
    return response


# 🔹 Inscription
@router.post("/register")
async def register(
    request: Request,
    nom: str = Form(...),
    prenom: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(User.email == username).first()
    if existing_user:
        return templates.TemplateResponse("auth/auth.html", {"request": request, "msg": "Cet email est déjà utilisé."})

    hashed_password = get_password_hash(password)
    new_user = User(email=username, password=hashed_password, nom=nom, prenom=prenom, is_active=False)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return templates.TemplateResponse(
        "auth/auth.html",
        {"request": request, "msg": "Inscription réussie. Votre compte est en attente de validation par un responsable."}
    )


# 🔹 Déconnexion
@router.get("/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/auth")
    response.delete_cookie("access_token")
    return response


# 🔹 Page de confirmation de déconnexion (optionnel)
@router.get("/logout_confirm", response_class=HTMLResponse)
async def logout_confirm(request: Request):
    return templates.TemplateResponse("auth/logout_confirm.html", {"request": request})

