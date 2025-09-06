import cv2
import time
import requests
from ultralytics import YOLO
from prometheus_client import start_http_server, Gauge
from flask import Flask, jsonify

# --- Configuration ---
ELASTIC_URL = "http://elasticsearch:9200/camera-alerts/_doc"
PROMETHEUS_PORT = 9158  # Port exposé pour Prometheus
FLASK_PORT = 7058       # Port Flask API

VIDEO_PATH = "/videos/input_video.mp4"  # ou /dev/video0 pour webcam
model = YOLO("yolov8n.pt")  # modèle léger

# Détecteur visage OpenCV
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# --- Métriques Prometheus ---
faces_gauge = Gauge('camera_faces_detected', 'Nombre de visages détectés')
phone_gauge = Gauge('camera_phone_detected', 'Téléphone détecté (1=oui, 0=non)')

# --- Lancement serveur Prometheus ---
start_http_server(PROMETHEUS_PORT)
print(f"[INFO] Prometheus server running on port {PROMETHEUS_PORT}")

# --- Serveur Flask (optionnel pour API REST) ---
app = Flask(__name__)
latest_alerts = []

@app.route('/camera/alerts', methods=['GET'])
def get_alerts():
    return jsonify(latest_alerts)

def send_elastic_alerts(alerts):
    global latest_alerts
    latest_alerts = alerts
    for alert in alerts:
        data = {
            "description": alert,
            "etat": "Ouvert",
            "date": time.strftime("%Y-%m-%dT%H:%M:%S")
        }
        try:
            requests.post(ELASTIC_URL, json=data, timeout=3)
        except Exception as e:
            print(f"[Erreur] Envoi alerte Elasticsearch : {e}")

# --- Analyse vidéo ---
def analyser_video():
    cap = cv2.VideoCapture(VIDEO_PATH)
    if not cap.isOpened():
        print("Erreur : impossible de lire la vidéo")
        return

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Fin de vidéo ou erreur lecture")
            break

        # Détection visage
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        nb_faces = len(faces)
        faces_gauge.set(nb_faces)

        # Détection téléphone
        results = model(frame)
        phone_detected = 0
        for r in results:
            for cls, conf in zip(r.boxes.cls, r.boxes.conf):
                if int(cls) == 67 and conf > 0.5:
                    phone_detected = 1
                    break
        phone_gauge.set(phone_detected)

        # Création alertes
        alerts = []
        if nb_faces > 1:
            alerts.append("Plusieurs personnes détectées → possible conversation")
        if phone_detected:
            alerts.append("Téléphone détecté en main d'employé")
        if nb_faces == 0:
            alerts.append("Aucun visage détecté → espace vide")

        send_elastic_alerts(alerts)
        time.sleep(0.5)

    cap.release()
    print("Analyse terminée")

if __name__ == '__main__':
    from threading import Thread
    # Lancer l'analyse vidéo dans un thread séparé
    Thread(target=analyser_video, daemon=True).start()
    # Lancer serveur Flask
    app.run(host='0.0.0.0', port=FLASK_PORT)

