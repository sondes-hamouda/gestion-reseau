from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import requests

router = APIRouter()
templates = Jinja2Templates(directory="templates")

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
    "pc3": "http://pc3:7020/pc3/config",
    "pc2": "http://pc2:7043/pc2/config",
    "pc1": "http://pc1:7004/pc1/config"
}

@router.get("/evenements", response_class=HTMLResponse)
async def get_all_evenements(request: Request):
    result = {}
    for name, url in COMPONENTS_URLS.items():
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()
            active = data.get("active", True) if isinstance(data, dict) else True
            result[name] = {
                "data": data,
                "active": active,
                "error": None
            }
        except Exception as e:
            result[name] = {
                "data": None,
                "active": False,
                "error": str(e)
            }

    sorted_evenements = sorted(result.items(), key=lambda x: x[0])

    return templates.TemplateResponse(
        "evenements/list.html",
        {"request": request, "evenements": sorted_evenements}
    )

@router.get("/evenements/{composant}", response_class=HTMLResponse)
async def get_evenement_detail(request: Request, composant: str):
    if composant not in COMPONENTS_URLS:
        raise HTTPException(status_code=404, detail="Composant non trouvé")
    try:
        response = requests.get(COMPONENTS_URLS[composant], timeout=5)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        data = {"error": str(e)}

    return templates.TemplateResponse(
        "evenements/view.html",
        {
            "request": request,
            "composant": composant,
            "data": data
        }
    )

