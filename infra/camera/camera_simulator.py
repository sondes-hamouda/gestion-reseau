import cv2
import time
import logging
import requests
import threading
from flask import Flask, jsonify
from prometheus_client import Gauge, start_http_server
from elasticsearch import Elasticsearch

# -------- CONFIGURATION --------
VIDEO_PATH = "video_test.mp4"
PROMETHEUS_PORT = 9102
FLASK_PORT = 7048
ELASTICSEARCH_URL = "http://elasticsearch:9200"
SERVER_R3_API_URL = "http://server_r3:5500/api/data"
EQUIPEMENT = "Camera"

# -------- LOGGING --------
logging.basicConfig(
    format='[%(asctime)s] %(levelname)s - %(message)s',
    level=logging.INFO
)

# -------- PROMETHEUS METRICS --------
person_detected = Gauge('camera_person_detected', '1 si personne détectée, sinon 0')
person_count = Gauge('camera_person_count', 'Nombre de personnes détectées')

# -------- INITIALISATION --------
app = Flask(__name__)

try:
    es_client = Elasticsearch(ELASTICSEARCH_URL)
    if not es_client.ping():
        logging.error("❌ Impossible de se connecter à Elasticsearch.")
        es_client = None
    else:
        logging.info("✅ Connexion Elasticsearch réussie.")
except Exception as e:
    logging.error(f"❌ Erreur lors de la connexion à Elasticsearch : {e}")
    es_client = None

# -------- FONCTIONS --------
def send_to_elasticsearch(doc):
    if es_client is None:
        logging.warning("⚠️ Client Elasticsearch non initialisé.")
        return
    try:
        es_client.index(index="camera_logs", document=doc)
        logging.info("✅ Données envoyées à Elasticsearch")
    except Exception as e:
        logging.error(f"❌ Erreur Elasticsearch : {e}")

def send_alert_to_elasticsearch(titre, description):
    if es_client is None:
        logging.warning("⚠️ Client Elasticsearch non initialisé, alerte non envoyée.")
        return
    alert_doc = {
        "titre": titre,
        "description": description,
        "etat": "Ouvert",
        "date": time.strftime('%Y-%m-%dT%H:%M:%S'),
        "equipement": EQUIPEMENT
    }
    try:
        es_client.index(index="camera-alerts", document=alert_doc)
        logging.info(f"✅ Alerte envoyée : {titre} - {description}")
    except Exception as e:
        logging.error(f"❌ Erreur envoi alerte Elasticsearch : {e}")

def send_to_server_r3(doc):
    try:
        resp = requests.post(SERVER_R3_API_URL, json=doc, timeout=2)
        if resp.status_code == 200:
            logging.info("✅ Données envoyées à R3")
        else:
            logging.warning(f"⚠️ Erreur R3 - code : {resp.status_code}")
    except requests.exceptions.RequestException as e:
        logging.error(f"❌ Connexion à R3 échouée : {e}")

def traitement_video():
    cap = cv2.VideoCapture(VIDEO_PATH)

    if not cap.isOpened():
        logging.error("❌ Impossible d'ouvrir la vidéo : %s", VIDEO_PATH)
        return

    body_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_fullbody.xml")
    if body_cascade.empty():
        logging.error("❌ Cascade Haar non chargée.")
        return

    logging.info("🎥 Analyse vidéo démarrée...")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logging.info("⏹️ Fin de la vidéo.")
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            bodies = body_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3)

            detected = 1 if len(bodies) > 0 else 0
            count = len(bodies)

            # MAJ des métriques Prometheus
            person_detected.set(detected)
            person_count.set(count)

            data = {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "equipement": EQUIPEMENT,
                "person_detected": detected,
                "person_count": count
            }

            send_to_elasticsearch(data)
            send_to_server_r3(data)

            # Envoi d'une alerte uniquement si au moins une personne détectée
            if detected == 1:
                send_alert_to_elasticsearch(
                    titre="Personne détectée par la caméra",
                    description=f"{count} personne(s) détectée(s) dans la vidéo à {data['timestamp']}"
                )

            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("🛑 Interruption par l'utilisateur.")
    finally:
        cap.release()
        logging.info("🏁 Traitement vidéo terminé.")

# -------- API FLASK --------
@app.route("/")
def index():
    return jsonify({"message": "Bienvenue sur l'API de la caméra."})

@app.route("/status")
def status():
    return jsonify({
        "equipement": EQUIPEMENT,
        "person_detected": person_detected._value.get(),
        "person_count": person_count._value.get()
    })

# -------- MAIN --------
def main():
    logging.info(f"🚀 Démarrage du serveur Prometheus sur le port {PROMETHEUS_PORT}...")
    start_http_server(PROMETHEUS_PORT)

    # Thread pour le traitement vidéo
    thread = threading.Thread(target=traitement_video)
    thread.daemon = True
    thread.start()

    # API Flask
    logging.info(f"🌐 Lancement de l'API Flask sur le port {FLASK_PORT}...")
    app.run(host="0.0.0.0", port=FLASK_PORT)

if __name__ == "__main__":
    main()

