from fastapi import FastAPI, Request, Depends
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from jose import JWTError, jwt
from typing import Optional
from fastapi.responses import HTMLResponse, RedirectResponse

# Routers
from routers.equipement import router as equipement_router
from routers.incidents import router as incidents_router
from routers.evenements import router as evenements_router
from routers.auth import router as auth_router
from routers import profile 

# Base de données
from utils.db import Base, engine
Base.metadata.create_all(bind=engine)

# JWT Config
SECRET_KEY = "votre_cle_secrete_super_secrete"  # 🔐 À mettre en variable d'environnement en prod
ALGORITHM = "HS256"

# Application FastAPI
app = FastAPI(
    title="SmartNet - Plateforme",
    version="1.0",
    description="Microservice principal de la plateforme SmartNet."
)

# Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 🔒 À restreindre à tes domaines frontend en prod
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Templates
templates = Jinja2Templates(directory="templates")



# Inclusion des routers

app.include_router(auth_router)
app.include_router(equipement_router)
app.include_router(incidents_router)
app.include_router(evenements_router)
app.include_router(profile.router)
# Utilitaire : récupère l'email utilisateur depuis le cookie JWT
def get_current_user(request: Request) -> Optional[str]:
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None

# Route racine → redirige vers /auth (page login/register)
@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/auth")

# Page d’accueil (après connexion)
@app.get("/accueil", response_class=HTMLResponse)
async def accueil(request: Request):
    return templates.TemplateResponse("accueil.html", {"request": request})



    
    

# Démarrage avec Uvicorn
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5002, reload=True)

