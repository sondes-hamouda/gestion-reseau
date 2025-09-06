from flask import Flask, request, jsonify
from prometheus_client import Gauge, start_http_server
from elasticsearch import Elasticsearch
import logging
import threading
import time
import requests
from datetime import datetime

# -------- CONFIGURATION --------
ELASTICSEARCH_URL = "http://elasticsearch:9200"
SERVER_SONORE_API_URL = "http://serveur_sonore:5600/api/alerte"

PROMETHEUS_METRICS_PORT = 9140
FLASK_API_PORT = 7040

SEUIL_MOUVEMENT = 1   # Seuil pour déclencher alerte capteur
SEUIL_PERSONNES = 1   # Seuil pour déclencher alerte caméra

# -------- INITIALISATION --------
app = Flask(__name__)
es_client = Elasticsearch(ELASTICSEARCH_URL)

# Métriques Prometheus
motion_detected_gauge = Gauge('motion_detected', 'Détection de mouvement (1=oui, 0=non)')
person_detected_gauge = Gauge('person_detected', 'Présence de personnes (1=oui, 0=non)')
person_count_gauge = Gauge('person_count', 'Nombre de personnes détectées')

logging.basicConfig(format='[%(asctime)s] %(levelname)s - %(message)s', level=logging.INFO)

# -------- FONCTION ENVOI ALERTES --------
def send_alert_to_sonore(data):
    """
    Envoie une alerte au serveur sonore si conditions atteintes
    """
    try:
        resp = requests.post(SERVER_SONORE_API_URL, json=data, timeout=2)
        if resp.status_code == 200:
            logging.info("🔔 Alerte sonore envoyée avec succès")
        else:
            logging.warning(f"⚠️ Erreur envoi alerte sonore, code: {resp.status_code}")
    except requests.exceptions.RequestException as e:
        logging.error(f"❌ Connexion au serveur sonore échouée: {e}")

def analyze_and_alert(data):
    """
    Analyse les données reçues et envoie alerte si nécessaire
    """
    equipement = data.get("equipement", "inconnu")

    # Caméra : si personnes détectées
    if equipement == "Camera":
        count = int(data.get("person_count", 0))
        if count >= SEUIL_PERSONNES:
            alert_data = {
                "equipement": equipement,
                "type": "person_detection",
                "person_count": count,
                "message": f"{count} personne(s) détectée(s)"
            }
            send_alert_to_sonore(alert_data)

    # Capteur de mouvement : si mouvement détecté
    elif equipement == "CapteurMouvement":
        motion = data.get("motion_detected", False)
        if motion:
            alert_data = {
                "equipement": equipement,
                "type": "motion",
                "message": "Mouvement détecté"
            }
            send_alert_to_sonore(alert_data)

# -------- ROUTE PRINCIPALE --------
@app.route('/api/data', methods=['POST'])
def receive_data():
    try:
        data = request.json
        if not data:
            return jsonify({"error": "Pas de données reçues"}), 400

        equipement = data.get("equipement", "inconnu")

        # Mise à jour métriques Prometheus
        if "motion_detected" in data:
            motion_detected_gauge.set(1 if data["motion_detected"] else 0)
        if "person_detected" in data:
            person_detected_gauge.set(1 if data["person_detected"] else 0)
        if "person_count" in data:
            try:
                person_count_gauge.set(int(data["person_count"]))
            except (ValueError, TypeError):
                logging.warning("person_count invalide reçu, ignoré")

        # Construction document pour Elasticsearch
        titre = f"Incident {equipement} détecté"
        description_parts = []

        if "motion_detected" in data:
            description_parts.append(f"Mouvement détecté : {'Oui' if data['motion_detected'] else 'Non'}")
        if "person_detected" in data:
            description_parts.append(f"Présence de personne : {'Oui' if data['person_detected'] else 'Non'}")
        if "person_count" in data:
            description_parts.append(f"Nombre de personnes détectées : {data['person_count']}")

        description = " | ".join(description_parts) if description_parts else "Aucune donnée spécifique"

        incident_doc = {
            "titre": titre,
            "description": description,
            "etat": "Ouvert",
            "date": datetime.utcnow().isoformat(),
            "equipement": equipement
        }

        # **TOUS les incidents vont dans le même index**
        index = "api_collector"

        # Envoi vers Elasticsearch
        es_client.index(index=index, document=incident_doc)
        logging.info(f"✅ Incident envoyé à Elasticsearch dans l'index {index}")

        # Analyse et envoi alertes en arrière-plan
        threading.Thread(target=analyze_and_alert, args=(data,), daemon=True).start()

        return jsonify({"status": "ok"}), 200

    except Exception as e:
        logging.error(f"❌ Erreur dans /api/data: {e}")
        return jsonify({"error": "Erreur serveur"}), 500

# -------- MAIN --------
if __name__ == "__main__":
    logging.info(f"🚀 Démarrage du serveur Prometheus sur le port {PROMETHEUS_METRICS_PORT}...")
    start_http_server(PROMETHEUS_METRICS_PORT)

    logging.info(f"🌐 Lancement de l'API Flask sur le port {FLASK_API_PORT}...")
    app.run(host="0.0.0.0", port=FLASK_API_PORT)

