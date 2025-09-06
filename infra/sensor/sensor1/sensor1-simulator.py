import time
import threading
import requests
import logging
import os
from flask import Flask, jsonify
from prometheus_client import Gauge, start_http_server
from elasticsearch import Elasticsearch
from datetime import datetime

# === Initialisation de l'application Flask ===
app = Flask(__name__)

# === Paramètres configurables via variables d'environnement ===
API_KEY = os.getenv("OPENWEATHERMAP_API_KEY")  # ✅ À définir dans .env ou docker-compose
CITY = os.getenv("CITY", "Monastir,TN")
PROMETHEUS_PORT = int(os.getenv("PROMETHEUS_PORT", 9110))
FLASK_PORT = int(os.getenv("FLASK_PORT", 7010))
ELASTICSEARCH_URL = os.getenv("ELASTICSEARCH_URL", "http://elasticsearch:9200")
CHECK_INTERVAL = int(os.getenv("CHECK_INTERVAL", 60))

EQUIPEMENT_NAME = "CapteurTempHum"

# === Initialisation du logger ===
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s - %(message)s')

# === Métriques Prometheus ===
temperature_gauge = Gauge('sensor1_temperature_celsius', 'Température en °C relevée par le capteur 1')
humidity_gauge = Gauge('sensor1_humidity_percent', 'Humidité relative en % relevée par le capteur 1')

# === Client Elasticsearch ===
try:
    es_client = Elasticsearch(ELASTICSEARCH_URL)
    if not es_client.ping():
        logging.warning("⚠️ Impossible de se connecter à Elasticsearch.")
except Exception as e:
    logging.error(f"❌ Erreur de connexion à Elasticsearch : {e}")
    es_client = None

# === Fonction pour envoyer des incidents à Elasticsearch au format incidents.py ===
def envoyer_notification(message, titre="Alerte Capteur Température/Humidité", etat="Ouvert"):
    if not es_client:
        logging.warning("⚠️ Elasticsearch non disponible, notification ignorée.")
        return
    try:
        incident_doc = {
            "equipement": EQUIPEMENT_NAME,
            "titre": titre,
            "description": message,
            "etat": etat,
            "date": datetime.utcnow().isoformat()
        }
        response = requests.post(f"{ELASTICSEARCH_URL}/sensor1-alerts/_doc", json=incident_doc)
        if response.status_code not in (200, 201):
            logging.warning(f"❌ Notification échouée : {response.status_code} - {response.text}")
        else:
            logging.info("✅ Incident envoyé à Elasticsearch : %s", incident_doc)
    except Exception as e:
        logging.error(f"❌ Erreur envoi notification : {e}")

# === Fonction principale de récupération météo ===
def fetch_weather():
    url = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric"
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        temp = data['main']['temp']
        humid = data['main']['humidity']
        logging.info(f"🌡️ Température: {temp}°C | 💧 Humidité: {humid}% à {CITY}")

        # MAJ Prometheus
        temperature_gauge.set(temp)
        humidity_gauge.set(humid)

        # Déclenchement alertes
        if temp > 35:
            envoyer_notification(f"🔥 Température élevée détectée : {temp}°C à {CITY}", titre="Température élevée")
        if humid > 90:
            envoyer_notification(f"💦 Humidité élevée détectée : {humid}% à {CITY}", titre="Humidité élevée")

    except Exception as e:
        logging.error(f"❌ Erreur récupération météo : {e}")

# === Thread de collecte périodique ===
def collecte_donnees():
    while True:
        fetch_weather()
        time.sleep(CHECK_INTERVAL)

# === Endpoint Flask ===
@app.route('/config', methods=['GET'])
def get_config():
    return jsonify({
        "city": CITY,
        "seuil_temperature": 35,
        "seuil_humidite": 90,
        "intervalle_de_verification": CHECK_INTERVAL
    })

# === Lancement ===
if __name__ == '__main__':
    # Lancement Prometheus exporter
    start_http_server(PROMETHEUS_PORT)
    logging.info(f"📈 Serveur Prometheus actif sur le port {PROMETHEUS_PORT}")

    # Démarrage de la collecte en arrière-plan
    threading.Thread(target=collecte_donnees, daemon=True).start()

    # Lancement du serveur Flask
    logging.info(f"🚀 Serveur Flask en écoute sur le port {FLASK_PORT}")
    app.run(host='0.0.0.0', port=FLASK_PORT)

