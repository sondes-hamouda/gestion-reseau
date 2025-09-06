from fastapi import APIRouter, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import requests
import os
import json
import docker
from docker.errors import NotFound, APIError

router = APIRouter(tags=["Evenements"])
templates = Jinja2Templates(directory="templates")
docker_client = docker.DockerClient(base_url='unix://var/run/docker.sock')

COMPONENTS_URLS = {
    "router_r0": "http://router_r0:7052/status",
    "router_r1": "http://router_r1:7051/status",
    "router_r3": "http://router_r3:7039/r3/status",
    "firewall_fw0": "http://firewall_fw0:7049/fw0",
    "firewall_fw1": "http://firewall_fw1:7050/fw1",
    "firewall_fw2": "http://firewall_fw2:7007/fw2",
    "api_collector": "http://api_collector:7040/api/data",
    "camera": "http://camera:7048/status",
    "ubuntu_machine": "http://ubuntu_machine:7042/",
    "sw_core1": "http://sw-core1:7005/sw-core1",
    "sw_core2": "http://sw-core2:7006/sw-core2",
    "sonor": "http://sonor:7045/sonor",
    "capteur_temp_hum": "http://capteur_temp_hum:7010/config",
    "motion_sensor": "http://motion_sensor:7047/motion_sensor/status",
    "pc1": "http://pc1:7004/pc1/config",
    "pc2": "http://pc2:7043/pc2/config",
    "pc3": "http://pc3:7020/pc3/config",
    "pc4": "http://pc4:7087/pc4/config",
    "pc5": "http://pc5:7041/pc5/config",
    "pc6": "http://pc6:7046/pc6/config",
    "pc7": "http://pc7:7053/pc7/config"
}

EVENTS_STORAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "custom_events.json")

# ----------------- Utilitaires -----------------

def load_events():
    if not os.path.exists(EVENTS_STORAGE_FILE):
        return []
    with open(EVENTS_STORAGE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_event(event):
    events = load_events()
    events.append(event)
    with open(EVENTS_STORAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(events, f, indent=2)

# ----------------- Routes -----------------

# Liste événements
@router.get("/evenements", response_class=HTMLResponse)
def list_evenements(request: Request):
    result = {}

    # Status composants Docker / Prometheus
    for name, url in COMPONENTS_URLS.items():
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json() if response.headers.get("Content-Type") == "application/json" else {}
            active = True
            try:
                container = docker_client.containers.get(name)
                active = container.status == "running"
            except:
                active = False
            result[name] = {"data": data, "active": active, "error": None}
        except Exception as e:
            result[name] = {"data": None, "active": False, "error": str(e)}

    # Ajouter événements custom
    custom_events = load_events()
    for idx, event in enumerate(custom_events):
        result[f"custom_{idx}"] = {"data": event, "active": True, "error": None}

    sorted_evenements = sorted(result.items(), key=lambda x: x[0])
    return templates.TemplateResponse("evenements/list.html", {"request": request, "evenements": sorted_evenements})


# Démarrer / arrêter un composant Docker (JSON)
@router.post("/evenements/{composant}/{action}", response_class=JSONResponse)
def control_docker_evenement(composant: str, action: str):
    if action not in ["start", "stop"]:
        raise HTTPException(status_code=400, detail="Action invalide. Utilisez 'start' ou 'stop'.")
    try:
        container = docker_client.containers.get(composant)
    except NotFound:
        raise HTTPException(status_code=404, detail="Conteneur non trouvé.")
    try:
        if action == "start":
            container.start()
        else:
            container.stop()
        return {"message": f"Conteneur {composant} {action} avec succès."}
    except APIError as e:
        raise HTTPException(status_code=500, detail=f"Erreur Docker: {str(e)}")


# Détail d'un événement
@router.get("/evenements/{composant}", response_class=HTMLResponse)
def detail_evenement(request: Request, composant: str):
    if composant.startswith("custom_"):
        idx = int(composant.split("_")[1])
        custom_events = load_events()
        if idx >= len(custom_events):
            raise HTTPException(status_code=404, detail="Événement custom non trouvé")
        data = custom_events[idx]
    else:
        try:
            response = requests.get(COMPONENTS_URLS[composant], timeout=5)
            response.raise_for_status()
            data = response.json() if response.headers.get("Content-Type") == "application/json" else {}
        except Exception as e:
            data = {"error": str(e)}
    try:
        container = docker_client.containers.get(composant)
        active = container.status == "running"
    except:
        active = False

    return templates.TemplateResponse("evenements/view.html", {
        "request": request,
        "composant": composant,
        "data": data,
        "active": active
    })


# Créer un événement custom
@router.post("/evenements/create", response_class=HTMLResponse)
def create_evenement(request: Request, composant: str = Form(...), message: str = Form(...)):
    event = {"composant": composant, "message": message}
    save_event(event)
    return RedirectResponse(url="/evenements", status_code=303)


# Page confirmation suppression événement custom
@router.get("/evenements/{composant}/delete", response_class=HTMLResponse)
def page_supprimer_evenement(request: Request, composant: str):
    if composant.startswith("custom_"):
        idx = int(composant.split("_")[1])
        custom_events = load_events()
        if idx >= len(custom_events):
            raise HTTPException(status_code=404, detail="Événement custom non trouvé")
        evenement = custom_events[idx]
        return templates.TemplateResponse("evenements/delete.html", {"request": request, "evenement": evenement, "composant": composant})
    else:
        raise HTTPException(status_code=400, detail="Impossible de supprimer un composant standard")


# Supprimer un événement custom (POST)
@router.post("/evenements/{composant}/delete", response_class=HTMLResponse)
def delete_evenement(composant: str):
    if composant.startswith("custom_"):
        idx = int(composant.split("_")[1])
        custom_events = load_events()
        if idx >= len(custom_events):
            raise HTTPException(status_code=404, detail="Événement custom non trouvé")
        del custom_events[idx]
        with open(EVENTS_STORAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(custom_events, f, indent=2)
        message = "Événement supprimé avec succès."
    else:
        raise HTTPException(status_code=400, detail="Impossible de supprimer un composant standard")

    return RedirectResponse(url="/evenements", status_code=303)

