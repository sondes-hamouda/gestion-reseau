from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import docker
from docker.errors import NotFound, APIError

router = APIRouter(tags=["Equipements"])

templates = Jinja2Templates(directory="templates")
docker_client = docker.DockerClient(base_url='unix://var/run/docker.sock')

# Déduire le type d'équipement à partir du nom du conteneur
def get_type_from_name(name: str) -> str:
    if name.startswith("router"):
        return "Routeur"
    elif name.startswith("firewall") or name.startswith("fw"):
        return "Pare-feu"
    elif name.startswith("sw") or "switch" in name:
        return "Switch"
    elif name.startswith("pc"):
        return "PC"
    elif name.startswith("capteur") or "sensor" in name:
        return "Capteur"
    elif "phone" in name:
        return "Téléphone"
    elif "camera" in name:
        return "Caméra"
    return "Inconnu"

# Récupérer tous les équipements (conteneurs Docker)
def get_all_equipements():
    try:
        containers = docker_client.containers.list(all=True)
    except Exception as e:
        print(f"[ERROR] Docker exception: {e}")
        return []

    equipements = []
    for container in containers:
        networks = container.attrs.get("NetworkSettings", {}).get("Networks", {})
        ip = "N/A"
        if "monitor-net" in networks:
            ip = networks["monitor-net"].get("IPAddress", "N/A")
        else:
            for net in networks.values():
                ip = net.get("IPAddress", "N/A")
                if ip != "N/A":
                    break

        equipements.append({
            "id": container.id[:12],
            "nom": container.name,
            "type": get_type_from_name(container.name),
            "ip": ip,
            "statut": "Actif" if container.status == "running" else "Inactif",
            "container_name": container.name
        })
    return equipements

# Route : liste des équipements
@router.get("/equipements", response_class=HTMLResponse)
def page_liste_equipements(request: Request):
    equipements = get_all_equipements()
    return templates.TemplateResponse("equipement/list.html", {"request": request, "equipements": equipements})

# Route : détail d’un équipement
@router.get("/equipements/{equip_id}", response_class=HTMLResponse)
def page_detail_equipement(request: Request, equip_id: str):
    try:
        container = docker_client.containers.get(equip_id)
    except NotFound:
        raise HTTPException(status_code=404, detail="Équipement non trouvé.")

    networks = container.attrs.get("NetworkSettings", {}).get("Networks", {})
    ip = "N/A"
    if "monitor-net" in networks:
        ip = networks["monitor-net"].get("IPAddress", "N/A")
    else:
        for net in networks.values():
            ip = net.get("IPAddress", "N/A")
            if ip != "N/A":
                break

    equipement = {
        "id": container.id[:12],
        "nom": container.name,
        "type": get_type_from_name(container.name),
        "ip": ip,
        "statut": "Actif" if container.status == "running" else "Inactif",
        "container_name": container.name,
    }

    return templates.TemplateResponse("equipement/view.html", {"request": request, "equipement": equipement})

