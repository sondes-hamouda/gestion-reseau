from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from routers.admin import router as admin_router
from routers.user import router as user_router
from routers.equipement import router as equipement_router
from routers.incidents import router as incidents_router
from routers.evenements import router as evenements_router

# Création des tables
from utils.db import Base, engine
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SmartNet - Plateforme Réseau",
    version="1.0",
    description="API pour la gestion des administrateurs, utilisateurs, équipements, incidents et événements."
)

# Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclusion des routers
app.include_router(admin_router)
app.include_router(user_router)
app.include_router(equipement_router)
app.include_router(incidents_router)
app.include_router(evenements_router)

# Templates pour rendering HTML
templates = Jinja2Templates(directory="templates")

# Route pour afficher le dashboard Grafana intégré (iframe)
@app.get("/grafana", response_class=HTMLResponse)
def grafana_dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/about_nous", response_class=HTMLResponse)
def grafana_dashboard(request: Request):
    return templates.TemplateResponse("about_nous.html", {"request": request})
# Route racine
@app.get("/")
def home():
    return {"message": "Bienvenue sur l'API SmartNet"}

# Lancement avec uvicorn si exécuté directement
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=5001, reload=True)

