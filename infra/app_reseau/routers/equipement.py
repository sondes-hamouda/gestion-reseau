from fastapi import APIRouter, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
import docker
from docker.errors import NotFound, APIError
from fastapi.templating import Jinja2Templates

router = APIRouter(tags=["Equipements"])

templates = Jinja2Templates(directory="templates")
docker_client = docker.DockerClient(base_url='unix://var/run/docker.sock')
from docker.types import EndpointConfig, NetworkingConfig

# ----------------- Fonctions utilitaires -----------------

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
    elif "app" in name:
        return "application"
    elif "camera" in name:
        return "Caméra"
    return "Inconnu"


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
            "nom":container.labels.get("service_name", container.name),

            "type": get_type_from_name(container.name),
            "ip": ip,
            "statut": "Actif" if container.status == "running" else "Inactif",
            "container_name": container.name
        })
    return equipements


def get_networks_info():
    networks_info = []
    networks = docker_client.networks.list()
    for net in networks:
        connected_containers = net.attrs.get("Containers", {})
        ips = []
        for c in connected_containers.values():
            ips.append(c.get("IPv4Address", "").split("/")[0])
        networks_info.append({
            "name": net.name,
            "ipam": net.attrs.get("IPAM", {}),
            "used_ips": ips
        })
    return networks_info


# ----------------- Routes -----------------

# Liste équipements
@router.get("/equipements", response_class=HTMLResponse)
def page_liste_equipements(request: Request, message: str = None):
    equipements = get_all_equipements()
    return templates.TemplateResponse("equipement/list.html", {"request": request, "equipements": equipements, "message": message})


# Page formulaire recherche
@router.get("/equipements/recherche", response_class=HTMLResponse)
def page_recherche(request: Request):
    context = {
        "request": request,
        "nom": "",
        "type": "",
        "ip": "",
        "statut": ""
    }
    return templates.TemplateResponse("equipement/cherche.html", context)


# Traitement recherche
@router.post("/equipements/rechercher", response_class=HTMLResponse)
def rechercher_equipements(
    request: Request,
    nom: str = Form(""),
    type: str = Form(""),
    ip: str = Form(""),
    statut: str = Form("")
):
    equipements = get_all_equipements()
    resultats = []

    for eq in equipements:
        if nom and nom.lower() not in eq["nom"].lower():
            continue
        if type and type.lower() not in eq["type"].lower():
            continue
        if ip and ip not in eq["ip"]:
            continue
        if statut:
            if statut.lower() == "actif" and eq["statut"] != "Actif":
                continue
            elif statut.lower() == "inactif" and eq["statut"] != "Inactif":
                continue
        resultats.append(eq)

    context = {
        "request": request,
        "equipements": resultats,
        "nom": nom,
        "type": type,
        "ip": ip,
        "statut": statut
    }
    return templates.TemplateResponse("equipement/list.html", context)


# Page confirmation suppression
@router.get("/equipements/{container_name}/supprimer", response_class=HTMLResponse)
def page_supprimer_confirmation(request: Request, container_name: str):
    try:
        container = docker_client.containers.get(container_name)
    except NotFound:
        raise HTTPException(status_code=404, detail="Conteneur non trouvé.")

    equipement = {
        "nom": container.labels.get("service_name", container.name),
        "container_name": container.name
    }
    return templates.TemplateResponse("equipement/delete.html", {"request": request, "equipement": equipement})


# POST suppression
@router.post("/equipements/{container_name}/supprimer", response_class=HTMLResponse)
def supprimer_equipement(request: Request, container_name: str):
    try:
        container = docker_client.containers.get(container_name)
        if container.status == "running":
            container.stop()
        container.remove()
    except NotFound:
        raise HTTPException(status_code=404, detail="Conteneur non trouvé.")
    except APIError as e:
        raise HTTPException(status_code=500, detail=f"Erreur Docker: {e.explanation}")

    message = "Équipement supprimé avec succès."
    equipements = get_all_equipements()
    return templates.TemplateResponse("equipement/list.html", {"request": request, "equipements": equipements, "message": message})


# Démarrer / arrêter conteneur (JSON response)
@router.post("/equipements/{container_name}/{action}", response_class=JSONResponse)
def control_docker_equipement(container_name: str, action: str):
    if action not in ["start", "stop"]:
        raise HTTPException(status_code=400, detail="Action invalide. Utilisez 'start' ou 'stop'.")

    try:
        container = docker_client.containers.get(container_name)
    except NotFound:
        raise HTTPException(status_code=404, detail="Conteneur non trouvé.")

    try:
        if action == "start":
            container.start()
        else:
            container.stop()
        return {"message": f"Conteneur {action} avec succès."}
    except APIError as e:
        raise HTTPException(status_code=500, detail=f"Erreur Docker: {e.explanation}")


# ----------------- Créer un container -----------------

# Page formulaire création


# Page formulaire création (GET)
@router.get("/equipements/creer", response_class=HTMLResponse)
def page_creer_equipement(request: Request):
    networks_info = get_networks_info()
    return templates.TemplateResponse(
        "equipement/create.html",
        {"request": request, "networks": networks_info, "nom": "", "image": "", "network": "", "ip": ""}
    )

# Création du container (POST)
@router.post("/equipements/creer", response_class=HTMLResponse)
def creer_equipement(
    request: Request,
    nom: str = Form(...),
    image: str = Form(...),
    network: str = Form(...),
    ip: str = Form(...)
):
    networks_info = get_networks_info()  # Toujours récupérer les réseaux pour le formulaire

    # Vérifier si le nom existe
    try:
        docker_client.containers.get(nom)
        message = f"Erreur : le nom {nom} est déjà utilisé."
        return templates.TemplateResponse(
            "equipement/create.html",
            {"request": request, "message": message, "networks": networks_info,
             "nom": nom, "image": image, "network": network, "ip": ip}
        )
    except NotFound:
        pass

    # Vérifier si IP libre
    try:
        net = docker_client.networks.get(network)
        used_ips = [c.get("IPv4Address", "").split("/")[0] for c in net.attrs.get("Containers", {}).values()]
        if ip in used_ips:
            message = f"Erreur : l'IP {ip} est déjà utilisée dans le réseau {network}."
            return templates.TemplateResponse(
                "equipement/create.html",
                {"request": request, "message": message, "networks": networks_info,
                 "nom": nom, "image": image, "network": network, "ip": ip}
            )
    except NotFound:
        message = f"Erreur : le réseau {network} n'existe pas."
        return templates.TemplateResponse(
            "equipement/create.html",
            {"request": request, "message": message, "networks": networks_info,
             "nom": nom, "image": image, "network": network, "ip": ip}
        )

    # Créer et démarrer le container puis le connecter au réseau avec IP fixe
    try:
        container = docker_client.containers.create(
            image=image,
            name=nom,
            hostname=nom,
            detach=True
        )

        # Connecter au réseau avec IP fixe
        net.connect(container, ipv4_address=ip)

        container.start()
        message = f"Container {nom} créé avec succès !"
    except APIError as e:
        message = f"Erreur Docker : {e.explanation}"

    equipements = get_all_equipements()
    return templates.TemplateResponse(
        "equipement/list.html",
        {"request": request, "equipements": equipements, "message": message}
    )

@router.get("/equipements/{equip_id}", response_class=HTMLResponse)
def page_detail_equipement(request: Request, equip_id: str):
    try:
        container = docker_client.containers.get(equip_id)
    except NotFound:
        raise HTTPException(status_code=404, detail="Équipement non trouvé.")

    networks = container.attrs.get("NetworkSettings", {}).get("Networks", {})
    # Créer un dictionnaire pour stocker toutes les IP par réseau
    network_ips = {}
    for net_name, net_data in networks.items():
        ip_address = net_data.get("IPAddress", "N/A")
        network_ips[net_name] = ip_address

    equipement = {
        "id": container.id[:12],
        "nom": container.labels.get("service_name", container.name),
        "type": get_type_from_name(container.name),
        "statut": "Actif" if container.status == "running" else "Inactif",
        "container_name": container.name,
        "networks": network_ips  # Toutes les IP par réseau
    }

    return templates.TemplateResponse("equipement/view.html", {"request": request, "equipement": equipement})

