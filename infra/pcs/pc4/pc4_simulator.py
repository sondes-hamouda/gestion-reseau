from flask import Flask, jsonify, request
from prometheus_client import start_http_server, Gauge
import time
import threading
import requests
import subprocess
import psutil

app = Flask(__name__)

# Métriques réseau
latence_swcore1 = Gauge('latence_vers_swcore1_pc4', 'Latence vers sw-core1 (ms) depuis PC4')
trafic = Gauge('trafic_reseau_pc4', 'Trafic réseau en temps réel (MB) sur PC4')
incident_detecte = Gauge('incident_detecte_pc4', 'Incident détecté sur le PC4')

# Métriques système
cpu_utilisation = Gauge('cpu_utilisation_pc4', 'Utilisation CPU de PC4 (%)')
memoire_utilisation = Gauge('memoire_utilisation_pc4', 'Utilisation mémoire RAM de PC4 (%)')
memoire_disponible = Gauge('memoire_disponible_pc4', 'Mémoire disponible (MB) sur PC4')
disque_utilisation = Gauge('disque_utilisation_pc4', 'Utilisation du disque principal (%) sur PC4')
nb_processus = Gauge('nombre_processus_pc4', 'Nombre de processus actifs sur PC4')

# Seuils d’alerte
seuil_trafic = 120.0  # MB
seuil_cpu = 1.0       # %
seuil_memoire_dispo = 100  # MB

hosts = {
    "swcore1": "sw-core1"
}

# Flags pour éviter alertes répétées
alerte_trafic_active = False
alerte_cpu_active = False
alerte_memoire_active = False

def mesurer_latence(host):
    try:
        result = subprocess.run(
            ['ping', '-c', '1', host],
            capture_output=True, text=True, timeout=2
        )
        if result.returncode == 0 and "time=" in result.stdout:
            return float(result.stdout.split("time=")[1].split(" ")[0])
    except Exception as e:
        print(f"[Erreur latence] {e}")
    return 0.0

def envoyer_notification(message, titre, etat="Ouvert"):
    try:
        notif_url = "http://elasticsearch:9200/pc4-alerts/_doc"
        data = {
            "titre": titre,
            "description": message,
            "etat": etat,
            "date": time.strftime("%Y-%m-%dT%H:%M:%S")
        }
        r = requests.post(notif_url, json=data, timeout=5)
        if r.status_code in (200, 201):
            print(f"[Notification envoyée] {titre} - {etat}")
        else:
            print(f"[Erreur notif] Status: {r.status_code} - {r.text}")
    except requests.exceptions.RequestException as e:
        print(f"[Erreur notif] Exception : {e}")

def simuler_activite():
    global alerte_trafic_active, alerte_cpu_active, alerte_memoire_active
    old_stats = psutil.net_io_counters()

    while True:
        # Mesure latence
        lat = mesurer_latence(hosts["swcore1"])
        latence_swcore1.set(lat)

        time.sleep(10)

        # Trafic réseau
        new_stats = psutil.net_io_counters()
        bytes_sent = new_stats.bytes_sent - old_stats.bytes_sent
        bytes_recv = new_stats.bytes_recv - old_stats.bytes_recv
        old_stats = new_stats
        total_mb = (bytes_sent + bytes_recv) / (1024 * 1024)
        trafic.set(total_mb)

        # Stats système
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        processes = len(psutil.pids())

        cpu_utilisation.set(cpu)
        memoire_utilisation.set(ram.percent)
        memoire_disponible.set(ram.available / (1024 * 1024))
        disque_utilisation.set(disk.percent)
        nb_processus.set(processes)

        # Alertes
        if total_mb > seuil_trafic and not alerte_trafic_active:
            envoyer_notification(f"Trafic élevé : {total_mb:.2f} MB", "Alerte PC4 : trafic élevé")
            alerte_trafic_active = True
            incident_detecte.set(1)
        elif total_mb <= seuil_trafic and alerte_trafic_active:
            envoyer_notification(f"Trafic normal : {total_mb:.2f} MB", "Alerte PC4 : trafic normal", "Résolu")
            alerte_trafic_active = False

        if cpu > seuil_cpu and not alerte_cpu_active:
            envoyer_notification(f"CPU élevé : {cpu:.2f}%", "Alerte PC4 : CPU élevé")
            alerte_cpu_active = True
            incident_detecte.set(1)
        elif cpu <= seuil_cpu and alerte_cpu_active:
            envoyer_notification(f"CPU normal : {cpu:.2f}%", "Alerte PC4 : CPU normal", "Résolu")
            alerte_cpu_active = False

        mem_dispo = ram.available / (1024 * 1024)
        if mem_dispo < seuil_memoire_dispo and not alerte_memoire_active:
            envoyer_notification(f"Mémoire faible : {mem_dispo:.2f} MB", "Alerte PC4 : mémoire faible")
            alerte_memoire_active = True
            incident_detecte.set(1)
        elif mem_dispo >= seuil_memoire_dispo and alerte_memoire_active:
            envoyer_notification(f"Mémoire normale : {mem_dispo:.2f} MB", "Alerte PC4 : mémoire normale", "Résolu")
            alerte_memoire_active = False

        if not (alerte_trafic_active or alerte_cpu_active or alerte_memoire_active):
            incident_detecte.set(0)

@app.route('/pc4/config', methods=['GET'])
def get_config():
    return jsonify({
        "latence": latence_swcore1._value.get(),
        "trafic": trafic._value.get(),
        "incident": incident_detecte._value.get(),
        "cpu": cpu_utilisation._value.get(),
        "ram_util": memoire_utilisation._value.get(),
        "ram_dispo": memoire_disponible._value.get(),
        "disk": disque_utilisation._value.get(),
        "processus": nb_processus._value.get(),
        "active": True,
        "seuil_trafic": seuil_trafic,
        "seuil_cpu": seuil_cpu,
        "seuil_memoire_dispo": seuil_memoire_dispo,
        "hosts": hosts
    })

@app.route('/pc4/config/seuil', methods=['POST'])
def set_seuil():
    global seuil_trafic, seuil_cpu, seuil_memoire_dispo
    data = request.get_json() or {}
    errors = {}

    try:
        if "seuil_trafic" in data:
            seuil_trafic = float(data["seuil_trafic"])
        if "seuil_cpu" in data:
            seuil_cpu = float(data["seuil_cpu"])
        if "seuil_memoire_dispo" in data:
            seuil_memoire_dispo = float(data["seuil_memoire_dispo"])
    except ValueError as e:
        errors["invalid_value"] = str(e)

    if errors:
        return jsonify({"errors": errors}), 400

    return jsonify({
        "status": "ok",
        "seuil_trafic": seuil_trafic,
        "seuil_cpu": seuil_cpu,
        "seuil_memoire_dispo": seuil_memoire_dispo
    })

if __name__ == '__main__':
    start_http_server(9128)  # Prometheus
    threading.Thread(target=simuler_activite, daemon=True).start()
    app.run(host='0.0.0.0', port=7087)  # Flask API

