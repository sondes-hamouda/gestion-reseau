from fastapi import APIRouter, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
import requests
import os
import json

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Dictionnaire des composants et leurs index Elasticsearch
ELASTICSEARCH_BASE_URLS = {
    "router_r0": "http://elasticsearch:9200/router0-alerts",
    "router_r1": "http://elasticsearch:9200/router-alerts",
    "router_r3": "http://elasticsearch:9200/r3-router-alerts",
    "firewall_fw0": "http://elasticsearch:9200/fw0-alerts",
    "firewall_fw1": "http://elasticsearch:9200/fw1-alerts",
    "firewall_fw2": "http://elasticsearch:9200/fw2-alerts",
    "motion_sensor": "http://elasticsearch:9200/motion_sensor_logs",
    "camera": "http://elasticsearch:9200/camera_logs",
    "ubuntu_machine": "http://elasticsearch:9200/ubuntu-alerts",
    "sw_core1": "http://elasticsearch:9200/sw-core1-alerts",
    "sw_core2": "http://elasticsearch:9200/sw-core2-alerts",
    "sonor": "http://elasticsearch:9200/logs-sonor",
    "capteur_temp_hum": "http://elasticsearch:9200/sensor1-alerts",
    "pc3": "http://elasticsearch:9200/pc3-alerts",
    "pc2": "http://elasticsearch:9200/pc2-alerts",
    "pc3": "http://elasticsearch:9200/pc4-alerts",
    "pc2": "http://elasticsearch:9200/pc5-alerts",
     "pc3": "http://elasticsearch:9200/pc6-alerts",
    "pc2": "http://elasticsearch:9200/pc7-alerts",
    "pc1": "http://elasticsearch:9200/pc1-alerts"
}

# Chargement de la base de connaissance (knowledge_base.json) avec chemin absolu robuste
KB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "knowledge_base.json")
try:
    with open(KB_PATH, "r", encoding="utf-8") as f:
        knowledge_base = json.load(f)
except FileNotFoundError:
    knowledge_base = []
    print(f"Warning: Fichier knowledge_base.json introuvable à {KB_PATH}")


def trouver_solution(description_incident: str) -> str:
    """
    Recherche une solution dans la base de connaissance par correspondance partielle et mots communs.
    Seuil de mots communs augmenté à 3 pour plus de précision.
    """
    description_incident = description_incident.lower()
    candidates = []
    for item in knowledge_base:
        probleme = item.get("probleme", "").lower()
        if not probleme:
            continue

        # Correspondance exacte ou partielle
        if probleme in description_incident or description_incident in probleme:
            return item.get("solution", "Solution non disponible")

        # Correspondance par mots communs
        mots_probleme = set(probleme.split())
        mots_description = set(description_incident.split())
        communs = mots_probleme.intersection(mots_description)

        if len(communs) >= 3:  # seuil augmenté
            candidates.append((len(communs), item.get("solution", "Solution non disponible")))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]

    return "Aucune solution spécifique trouvée. Veuillez vérifier la connexion à Elasticsearch, l'existence de l'index et les permissions."


class Incident(BaseModel):
    titre: str = Field(..., example="Perte de connexion")
    description: str = Field(..., example="Le routeur R1 ne répond plus depuis 14h.")
    etat: str = Field(..., example="Ouvert")
    date: str = Field(..., example="2025-07-28")


@router.get("/incidents", response_class=HTMLResponse)
def incidents_home(request: Request, size: int = 10):
    all_incidents = []

    for component, base_url in ELASTICSEARCH_BASE_URLS.items():
        try:
            search_url = f"{base_url}/_search"
            query = {
                "size": size,
                "sort": [{"date": {"order": "desc"}}],
                "query": {"match_all": {}}
            }
            response = requests.get(search_url, json=query, timeout=5)
            response.raise_for_status()
            hits = response.json().get("hits", {}).get("hits", [])

            for hit in hits:
                incident = {**hit["_source"], "_id": hit["_id"], "component": component}
                all_incidents.append(incident)

        except requests.RequestException:
            # Ignorer erreurs individuelles par composant
            continue

    # Tri par date (supposée au format ISO), sinon adapter le tri
    all_incidents = sorted(all_incidents, key=lambda x: x.get("date", ""), reverse=True)

    return templates.TemplateResponse("incidents/list.html", {
        "request": request,
        "incidents": all_incidents,
        "component": "Tous composants",
        "composants": list(ELASTICSEARCH_BASE_URLS.keys())
    })


@router.get("/incidents/{component}/list", response_class=HTMLResponse)
def list_incidents_component(request: Request, component: str, size: int = 10):
    base_url = ELASTICSEARCH_BASE_URLS.get(component)
    if not base_url:
        raise HTTPException(status_code=404, detail="Composant inconnu")

    try:
        search_url = f"{base_url}/_search"
        query = {
            "size": size,
            "sort": [{"date": {"order": "desc"}}],
            "query": {"match_all": {}}
        }
        response = requests.get(search_url, json=query, timeout=5)
        response.raise_for_status()
        hits = response.json().get("hits", {}).get("hits", [])
        incidents = [{**hit["_source"], "_id": hit["_id"]} for hit in hits]
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Erreur Elasticsearch: {str(e)}")

    return templates.TemplateResponse("incidents/list.html", {
        "request": request,
        "incidents": incidents,
        "component": component,
        "composants": list(ELASTICSEARCH_BASE_URLS.keys())
    })


@router.get("/incidents/{component}/view/{incident_id}", response_class=HTMLResponse)
def get_incident_detail(request: Request, component: str, incident_id: str):
    base_url = ELASTICSEARCH_BASE_URLS.get(component)
    if not base_url:
        raise HTTPException(status_code=404, detail="Composant inconnu")

    try:
        url = f"{base_url}/_doc/{incident_id}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        if not data.get("found", False):
            raise HTTPException(status_code=404, detail="Incident non trouvé")
        incident = data["_source"]
        incident["_id"] = incident_id
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Erreur Elasticsearch: {str(e)}")

    return templates.TemplateResponse("incidents/view.html", {
        "request": request,
        "incident": incident,
        "component": component
    })


@router.get("/incidents/{component}/solution/{incident_id}", response_class=HTMLResponse)
def get_incident_solution(request: Request, component: str, incident_id: str):
    base_url = ELASTICSEARCH_BASE_URLS.get(component)
    if not base_url:
        raise HTTPException(status_code=404, detail="Composant inconnu")

    try:
        url = f"{base_url}/_doc/{incident_id}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        if not data.get("found", False):
            raise HTTPException(status_code=404, detail="Incident non trouvé")
        incident = data["_source"]
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Erreur Elasticsearch: {str(e)}")

    description = incident.get("description", "")
    solution = trouver_solution(description)

    return templates.TemplateResponse("incidents/solution.html", {
        "request": request,
        "incident": incident,
        "solution": solution,
        "component": component
    })


@router.get("/incidents/create", response_class=HTMLResponse)
def show_create_form(request: Request):
    return templates.TemplateResponse("incidents/create.html", {
        "request": request,
        "composants": list(ELASTICSEARCH_BASE_URLS.keys())
    })


@router.post("/incidents/create")
def create_incident_from_form(
    request: Request,
    component: str = Form(...),
    titre: str = Form(...),
    description: str = Form(...),
    etat: str = Form(...),
    date: str = Form(...)
):
    base_url = ELASTICSEARCH_BASE_URLS.get(component)
    if not base_url:
        raise HTTPException(status_code=404, detail="Composant inconnu")

    data = {
        "titre": titre,
        "description": description,
        "etat": etat,
        "date": date
    }

    try:
        index_url = f"{base_url}/_doc"
        response = requests.post(index_url, json=data, timeout=5)
        response.raise_for_status()
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Erreur Elasticsearch: {str(e)}")

    return RedirectResponse(url=f"/incidents/{component}/list", status_code=303)


@router.post("/incidents/{component}/delete/{incident_id}")
def delete_incident(component: str, incident_id: str):
    base_url = ELASTICSEARCH_BASE_URLS.get(component)
    if not base_url:
        raise HTTPException(status_code=404, detail="Composant inconnu")

    try:
        delete_url = f"{base_url}/_doc/{incident_id}"
        response = requests.delete(delete_url, timeout=5)
        response.raise_for_status()
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Erreur Elasticsearch: {str(e)}")

    return RedirectResponse(url=f"/incidents/{component}/list", status_code=303)

