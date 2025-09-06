from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import requests

router = APIRouter()
templates = Jinja2Templates(directory="templates")

# Liste des composants pour lesquels les incidents peuvent être consultés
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
    "pc1": "http://elasticsearch:9200/pc1-alerts"
}

@router.get("/incidents", response_class=HTMLResponse)
def incidents_home(request: Request, size: int = 10):
    """
    Page principale affichant la liste des incidents pour tous les composants.
    """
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
        except Exception:
            pass  # Ignore erreurs pour continuer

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
    except Exception as e:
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
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erreur Elasticsearch: {str(e)}")

    return templates.TemplateResponse("incidents/view.html", {
        "request": request,
        "incident": incident,
        "component": component
    })

