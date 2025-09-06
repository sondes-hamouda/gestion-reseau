from prometheus_api_client import PrometheusConnect
from flask import Flask
from datetime import datetime, timedelta
import time
import threading
import requests
import docker  # Pour gérer les conteneurs Docker

app = Flask(__name__)

ELASTICSEARCH_BASE_URL = "http://elasticsearch:9200/container-alerts/_doc"

# ---------- Notification vers Elasticsearch ----------
def envoyer_notification(message, titre="Alerte système", etat="Ouvert", equipement=""):
    try:
        incident_doc = {
            "equipement": equipement,
            "titre": titre,
            "description": message,
            "etat": etat,
            "date": datetime.utcnow().isoformat()
        }
        r = requests.post(ELASTICSEARCH_BASE_URL, json=incident_doc)
        if r.status_code not in (200, 201):
            print(f"[Erreur] Notification non envoyée : {r.status_code} - {r.text}")
        else:
            print("📩 Notification envoyée :", incident_doc)
    except Exception as e:
        print(f"[Erreur Notification] {e}")

# ---------- Collecte métriques CPU et Mémoire depuis Prometheus ----------
def collect_prometheus_metrics():
    prom = PrometheusConnect(url="http://prometheus:9090", disable_ssl=True)
    
    query_cpu = '100 - (avg by (instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)'
    query_mem = '(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100'

    end_time = datetime.now()
    start_time = end_time - timedelta(minutes=15)

    data_cpu = prom.get_metric_range_data(query_cpu, start_time, end_time)
    data_mem = prom.get_metric_range_data(query_mem, start_time, end_time)

    return data_cpu, data_mem

# ---------- Gestion conteneur Docker via IA ----------
client = docker.from_env()

def redemarrer_conteneur(instance_name):
    try:
        container = client.containers.get(instance_name)
        print(f"🔄 Redémarrage du conteneur {instance_name}...")
        container.restart()
        envoyer_notification(
            f"🤖 IA : Conteneur {instance_name} redémarré suite à surcharge CPU ou mémoire.",
            titre="Redémarrage automatique",
            etat="Fermé",
            equipement=instance_name
        )
    except Exception as e:
        print(f"[Erreur Docker] Impossible de redémarrer {instance_name} : {e}")

def ia_surveillance():
    while True:
        data_cpu, data_mem = collect_prometheus_metrics()

        for serie_cpu, serie_mem in zip(data_cpu, data_mem):
            instance = serie_cpu['metric'].get('instance', 'unknown')

            # Dernières valeurs CPU et mémoire
            cpu_val = float(serie_cpu['values'][-1][1])
            mem_val = float(serie_mem['values'][-1][1])

            print(f"🤖 {instance} — CPU: {cpu_val:.2f}%, Mémoire: {mem_val:.2f}%")

            # Vérification seuils
            if cpu_val > 90 or mem_val > 85:
                redemarrer_conteneur(instance)

        time.sleep(60)

# ---------- Thread pour collecte périodique ----------
def collecte_periodique():
    while True:
        print("📡 Analyse Prometheus et collecte métriques...")
        collect_prometheus_metrics()
        print("✅ Collecte terminée.")
        time.sleep(60)

# ---------- Main ----------
if __name__ == "__main__":
    threading.Thread(target=collecte_periodique, daemon=True).start()
    threading.Thread(target=ia_surveillance, daemon=True).start()
    
    print("📡 API en écoute sur :7042/")
    app.run(host='0.0.0.0', port=7042)

