from flask import Flask, jsonify, request
from prometheus_client import start_http_server, Gauge
import threading
import time
import random
import requests
from playsound import playsound
from datetime import datetime

app = Flask(__name__)

EQUIPEMENT_NAME = "Sonor"
SERVER_API_URL = "http://serveur_api:5500/api/data"  # URL de l’API centrale
ELASTICSEARCH_URL = "http://elasticsearch:9200/logs-sonor/_doc"  # Adaptable selon ton réseau Docker

# Métriques Prometheus locales
sonor_level_gauge = Gauge('sonor_level_db', 'Niveau sonore en décibels', ['equipement'])

latest_values = {}

# --- Fonction pour envoyer un incident structuré vers Elasticsearch ---
def log_to_elasticsearch(message, level="info", sonor_level=None):
    try:
        incident_doc = {
            "equipement": EQUIPEMENT_NAME,
            "titre": "Alerte niveau sonore",
            "description": message,
            "etat": "Ouvert",
            "date": datetime.utcnow().isoformat(),
        }
        if sonor_level is not None:
            incident_doc["sonor_level_db"] = sonor_level

        response = requests.post(ELASTICSEARCH_URL, json=incident_doc, timeout=2)
        if response.status_code not in (200, 201):
            print(f"❌ Elasticsearch erreur {response.status_code}: {response.text}")
        else:
            print(f"✅ Incident envoyé à Elasticsearch : {incident_doc}")
    except Exception as e:
        print(f"❌ Erreur envoi incident vers Elasticsearch: {e}")

# --- Thread de simulation des données et envoi au serveur ---
def update_metrics_and_send():
    while True:
        sonor_level = round(random.uniform(30, 90), 1)

        # Mise à jour Prometheus
        sonor_level_gauge.labels(equipement=EQUIPEMENT_NAME).set(sonor_level)
        latest_values['sonor_level_db'] = sonor_level

        # 🚨 Niveau élevé → Alerte locale + log structuré
        if sonor_level > 80:
            alert_message = f"Niveau sonore élevé détecté : {sonor_level} dB !"
            print(f"🚨 {alert_message}")
            log_to_elasticsearch(alert_message, level="warning", sonor_level=sonor_level)
            try:
                playsound("alerte.mp3")
            except Exception as e:
                print(f"❌ Erreur lecture alerte: {e}")

        # Envoi des données au serveur API (indépendant de l'incident)
        data = {
            "equipement": EQUIPEMENT_NAME,
            "sonor_level_db": sonor_level
        }

        try:
            resp = requests.post(SERVER_API_URL, json=data, timeout=2)
            if resp.status_code == 200:
                print(f"✅ Données sonor envoyées au serveur: {data}")
            else:
                print(f"❌ Erreur serveur {resp.status_code} lors de l'envoi des données sonor")
        except requests.exceptions.RequestException as e:
            print(f"❌ Échec connexion serveur API: {e}")

        time.sleep(10)

# --- API REST : consulter les données ---
@app.route("/sonor", methods=["GET"])
def get_sonor_data():
    return jsonify(latest_values)

# --- API REST : recevoir une alerte ---
@app.route('/api/alerte', methods=['POST'])
def recevoir_alerte():
    data = request.json
    if not data or "alerte" not in data:
        return jsonify({"error": "Alerte manquante"}), 400
    message = data["alerte"]
    print(f"🚨 ALERTE REÇUE: {message}")
    log_to_elasticsearch(f"Alerte reçue du serveur : {message}", level="critical")
    try:
        playsound("alerte.mp3")
    except Exception as e:
        print(f"❌ Erreur lecture son alerte: {e}")
    return jsonify({"status": "alerte reçue"}), 200

# --- Point d’entrée ---
if __name__ == '__main__':
    start_http_server(9145)
    print("🔊 Capteur sonore Prometheus actif sur :9145/metrics")

    threading.Thread(target=update_metrics_and_send, daemon=True).start()

    print("📡 API REST capteur sonore en écoute sur :7045")
    app.run(host='0.0.0.0', port=7045)

