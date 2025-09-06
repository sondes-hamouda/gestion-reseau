import cv2
import time
import logging
import requests
import threading
from flask import Flask, jsonify
from prometheus_client import Gauge, start_http_server
from elasticsearch import Elasticsearch
from datetime import datetime

# -------- CONFIGURATION --------
VIDEO_PATH = "video_test.mp4"  # Fichier vidéo simulant la scène
PROMETHEUS_PORT = 9147         # Port pour Prometheus
FLASK_PORT = 7047              # Port API Flask
ELASTICSEARCH_URL = "http://elasticsearch:9200"
SERVER_R3_API_URL = "http://server_r3:5500/api/data"
SENSOR_ID = "capteur_01"      # Identifiant unique du capteur
EQUIPEMENT_NAME = "motion_sensor"

# -------- LOGGING --------
logging.basicConfig(
    format='[%(asctime)s] %(levelname)s - %(message)s',
    level=logging.INFO
)

# -------- MÉTRIQUES PROMETHEUS --------
motion_detected_gauge = Gauge('motion_detected', 'Détection de mouvement (1=oui, 0=non)')

# -------- INITIALISATION CLIENTS --------
es_client = Elasticsearch(ELASTICSEARCH_URL)

try:
    es_client.info()
    logging.info("🔗 Connexion Elasticsearch OK")
except Exception as e:
    logging.error(f"❌ Connexion Elasticsearch échouée : {e}")

# -------- FLASK API --------
app = Flask(__name__)

# Variable globale pour stocker la dernière détection
last_motion = {
    "detected": False,
    "pixels": 0,
    "timestamp": None
}

@app.route("/motion_sensor")
def motion_sensor():
    return jsonify({
        "status": "🟢 Capteur de mouvement opérationnel",
        "sensor_id": SENSOR_ID,
        "type": "mouvement",
        "description": "Détecteur de mouvement avec surveillance vidéo, Prometheus et Elasticsearch"
    })

@app.route("/motion_sensor/status")
def motion_sensor_status():
    return jsonify({
        "sensor_id": SENSOR_ID,
        "motion_detected": last_motion["detected"],
        "motion_pixels": last_motion["pixels"],
        "last_detection": last_motion["timestamp"]
    })

# -------- ENVOI DONNÉES --------
def send_to_elasticsearch(detected, pixels, timestamp):
    try:
        incident_doc = {
            "equipement": EQUIPEMENT_NAME,
            "titre": "Détection de mouvement" if detected else "Aucun mouvement détecté",
            "description": f"Mouvement détecté: {detected}, Pixels détectés: {pixels}",
            "etat": "Ouvert" if detected else "Fermé",
            "date": timestamp
        }
        es_client.index(index="motion_sensor_logs", document=incident_doc)
        logging.info(f"✅ Incident envoyé à Elasticsearch: {incident_doc}")
    except Exception as e:
        logging.error(f"❌ Elasticsearch error: {e}")

def send_to_server_r3(doc):
    try:
        resp = requests.post(SERVER_R3_API_URL, json=doc, timeout=2)
        if resp.status_code == 200:
            logging.info("✅ Données envoyées au serveur relié à R3")
        else:
            logging.error(f"❌ Erreur HTTP serveur R3 : code {resp.status_code}")
    except requests.exceptions.RequestException as e:
        logging.error(f"❌ Connexion serveur R3 échouée : {e}")

# -------- DÉTECTION MOUVEMENT --------
def simuler_activite():
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        logging.error(f"❌ Impossible d'ouvrir la vidéo : {VIDEO_PATH}")
        return

    _, prev_frame = cap.read()
    if prev_frame is None:
        logging.error("❌ Vidéo vide")
        return
    prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)

    while True:
        ret, frame = cap.read()
        if not ret:
            logging.info("🎞️ Fin de la vidéo - redémarrage")
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        diff = cv2.absdiff(prev_gray, gray)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        motion_pixels = cv2.countNonZero(thresh)

        detected = motion_pixels > 500
        motion_detected_gauge.set(1 if detected else 0)

        timestamp = datetime.utcnow().isoformat()
        last_motion.update({
            "detected": detected,
            "pixels": int(motion_pixels),
            "timestamp": timestamp
        })

        data = {
            "timestamp": timestamp,
            "motion_detected": detected,
            "motion_pixels": int(motion_pixels),
            "sensor_id": SENSOR_ID,
            "type": "mouvement",
            "equipement": "CapteurMouvement" 
        }

        logging.info(f"🎯 Mouvement détecté: {detected}, Pixels: {motion_pixels}")

        send_to_elasticsearch(detected, motion_pixels, timestamp)
        send_to_server_r3(data)

        prev_gray = gray
        time.sleep(1)

    cap.release()
    logging.info("🛑 Fin du programme capteur de mouvement.")

# -------- POINT D’ENTRÉE --------
def main():
    logging.info("🚀 Démarrage du capteur de mouvement avec API Flask")
    start_http_server(PROMETHEUS_PORT)
    logging.info(f"📡 Prometheus actif sur :{PROMETHEUS_PORT}/metrics")

    # Thread de détection de mouvement
    threading.Thread(target=simuler_activite, daemon=True).start()

    # Lancer l’API Flask
    app.run(host='0.0.0.0', port=FLASK_PORT)

if __name__ == "__main__":
    main()

