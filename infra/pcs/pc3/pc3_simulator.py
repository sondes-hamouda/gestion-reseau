from flask import Flask, jsonify, request
from prometheus_client import start_http_server, Gauge
import time
import threading
import requests
import subprocess
import psutil

app = Flask(__name__)

# Métriques réseau
latence_swcore2 = Gauge('latence_vers_swcore2_pc3', 'Latence vers sw-core2 (ms)')
bande_passante = Gauge('bande_passante_pc3', 'Bande passante utilisée par PC3 (Mbps)')
trafic = Gauge('trafic_reseau_pc3', 'Trafic réseau en temps réel (MB)')
incident_detecte = Gauge('incident_detecte_pc3', 'Incident détecté sur le PC3')

# Métriques système
cpu_utilisation = Gauge('cpu_utilisation_pc3', 'Utilisation CPU de PC3 (%)')
memoire_utilisation = Gauge('memoire_utilisation_pc3', 'Utilisation mémoire RAM de PC3 (%)')
memoire_disponible = Gauge('memoire_disponible_pc3', 'Mémoire disponible (MB)')
disque_utilisation = Gauge('disque_utilisation_pc3', 'Utilisation du disque principal (%)')
nb_processus = Gauge('nombre_processus_pc3', 'Nombre de processus actifs sur PC3')

# Seuils d’alerte
seuil_trafic = 100.0  # MB
seuil_cpu = 80.0      # %
seuil_memoire_dispo = 100  # MB

hosts = {
    "swcore2": "sw-core2"
}

# Flags d’alerte pour éviter répétitions
alerte_trafic_active = False
alerte_cpu_active = False
alerte_memoire_active = False

def mesurer_latence(host):
    try:
        result = subprocess.run(['ping', '-c', '1', host],
                                capture_output=True, text=True, timeout=2)
        if "time=" in result.stdout:
            return float(result.stdout.split("time=")[1].split(" ")[0])
    except Exception:
        pass
    return 0.0

def envoyer_notification(message, titre, etat="Ouvert"):
    try:
        notif_url = "http://elasticsearch:9200/pc3-alerts/_doc"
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
            print(f"[Erreur] Notification non envoyée, status code: {r.status_code}, réponse: {r.text}")
    except requests.exceptions.RequestException as e:
        print(f"[Erreur Notification] Exception lors de l'envoi : {e}")

def simuler_activite():
    global seuil_trafic, alerte_trafic_active, alerte_cpu_active, alerte_memoire_active
    old_stats = psutil.net_io_counters()

    while True:
        lat = mesurer_latence(hosts["swcore2"])
        latence_swcore2.set(lat)

        time.sleep(10)

        new_stats = psutil.net_io_counters()
        bytes_sent = new_stats.bytes_sent - old_stats.bytes_sent
        bytes_recv = new_stats.bytes_recv - old_stats.bytes_recv
        old_stats = new_stats

        total_mb = (bytes_sent + bytes_recv) / (1024 * 1024)
        bande_passante_mbps = (total_mb * 8) / 10  # conversion en Mbps sur la fenêtre de 10s
        bande_passante.set(bande_passante_mbps)
        trafic.set(total_mb)

        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        processes = len(psutil.pids())

        cpu_utilisation.set(cpu)
        memoire_utilisation.set(ram.percent)
        memoire_disponible.set(ram.available / (1024 * 1024))
        disque_utilisation.set(disk.percent)
        nb_processus.set(processes)

        # Alertes trafic
        if total_mb > seuil_trafic:
            incident_detecte.set(1)
            if not alerte_trafic_active:
                msg = f"Trafic élevé : {total_mb:.2f} MB (seuil: {seuil_trafic})"
                envoyer_notification(msg, "Alerte PC3 : trafic élevé", etat="Ouvert")
                alerte_trafic_active = True
        else:
            if alerte_trafic_active:
                msg = f"Trafic revenu à la normale : {total_mb:.2f} MB"
                envoyer_notification(msg, "Alerte PC3 : trafic normal", etat="Résolu")
                alerte_trafic_active = False

        # Alertes CPU
        if cpu > seuil_cpu:
            incident_detecte.set(1)
            if not alerte_cpu_active:
                msg = f"Utilisation CPU élevée : {cpu:.2f}% (seuil: {seuil_cpu}%)"
                envoyer_notification(msg, "Alerte PC3 : CPU élevé", etat="Ouvert")
                alerte_cpu_active = True
        else:
            if alerte_cpu_active:
                msg = f"CPU revenu à la normale : {cpu:.2f}%"
                envoyer_notification(msg, "Alerte PC3 : CPU normal", etat="Résolu")
                alerte_cpu_active = False

        # Alertes mémoire disponible
        memoire_mb = ram.available / (1024 * 1024)
        if memoire_mb < seuil_memoire_dispo:
            incident_detecte.set(1)
            if not alerte_memoire_active:
                msg = f"Mémoire disponible faible : {memoire_mb:.2f} MB (seuil: {seuil_memoire_dispo} MB)"
                envoyer_notification(msg, "Alerte PC3 : mémoire faible", etat="Ouvert")
                alerte_memoire_active = True
        else:
            if alerte_memoire_active:
                msg = f"Mémoire disponible revenue à la normale : {memoire_mb:.2f} MB"
                envoyer_notification(msg, "Alerte PC3 : mémoire normale", etat="Résolu")
                alerte_memoire_active = False

        if not (alerte_trafic_active or alerte_cpu_active or alerte_memoire_active):
            incident_detecte.set(0)

@app.route('/pc3/config', methods=['GET'])
def get_config_pc1():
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


@app.route('/pc3/config/seuil', methods=['POST'])
def set_seuil_pc3():
    global seuil_trafic, seuil_cpu, seuil_memoire_dispo
    data = request.get_json() or {}
    errors = {}
    if "seuil_trafic" in data:
        try:
            seuil_trafic = float(data["seuil_trafic"])
        except ValueError:
            errors["seuil_trafic"] = "Valeur de seuil_trafic invalide"
    if "seuil_cpu" in data:
        try:
            seuil_cpu = float(data["seuil_cpu"])
        except ValueError:
            errors["seuil_cpu"] = "Valeur de seuil_cpu invalide"
    if "seuil_memoire_dispo" in data:
        try:
            seuil_memoire_dispo = float(data["seuil_memoire_dispo"])
        except ValueError:
            errors["seuil_memoire_dispo"] = "Valeur de seuil_memoire_dispo invalide"
    if errors:
        return jsonify({"errors": errors}), 400
    return jsonify({
        "status": "ok",
        "seuil_trafic": seuil_trafic,
        "seuil_cpu": seuil_cpu,
        "seuil_memoire_dispo": seuil_memoire_dispo
    })

if __name__ == '__main__':
    start_http_server(9133)  # Port Prometheus pour PC3
    threading.Thread(target=simuler_activite, daemon=True).start()
    app.run(host='0.0.0.0', port=7020)  # Port Flask pour PC3

