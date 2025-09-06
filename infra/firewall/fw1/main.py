from flask import Flask, jsonify
from prometheus_client import start_http_server, Gauge
import subprocess
import time
import threading
import psutil
import requests
import os

app = Flask(__name__)

# --- Métriques Prometheus ---
iptables_input_rules_gauge = Gauge('iptables_input_rules', 'Number of iptables INPUT rules')
iptables_output_rules_gauge = Gauge('iptables_output_rules', 'Number of iptables OUTPUT rules')
iptables_forward_rules_gauge = Gauge('iptables_forward_rules', 'Number of iptables FORWARD rules')
iptables_drop_packets_gauge = Gauge('iptables_drop_packets', 'Number of packets dropped by firewall')

cpu_percent_gauge = Gauge('cpu_percent', 'CPU usage percent')
mem_total_gauge = Gauge('memory_total_mb', 'Total memory in MB')
mem_available_gauge = Gauge('memory_available_mb', 'Available memory in MB')
conn_count_gauge = Gauge('active_connections', 'Number of active connections')

# --- Config Elasticsearch ---
ELASTICSEARCH_HOST = os.environ.get("ELASTICSEARCH_HOST", "elasticsearch")
ELASTICSEARCH_INDEX = "fw1-alerts"
ELASTICSEARCH_URL = f"http://{ELASTICSEARCH_HOST}:9200/{ELASTICSEARCH_INDEX}/_doc"

def run_cmd(cmd):
    try:
        return subprocess.check_output(cmd, shell=True).decode()
    except Exception as e:
        print(f"[ERREUR] Commande échouée : {cmd}\n{e}")
        return ""

def count_iptables_rules(chain):
    output = run_cmd(f"iptables -L {chain} -v -n")
    lines = output.strip().splitlines()
    return max(0, len(lines) - 2)

def count_drop_packets():
    total = 0
    for chain in ["INPUT", "OUTPUT", "FORWARD"]:
        output = run_cmd(f"iptables -L {chain} -v -n")
        for line in output.strip().splitlines()[2:]:
            if "DROP" in line:
                parts = line.split()
                if parts and parts[0].isdigit():
                    total += int(parts[0])
    return total

def count_active_connections():
    output = run_cmd("netstat -tun | grep ESTABLISHED | wc -l")
    try:
        return int(output.strip())
    except:
        return 0

def get_cpu_usage():
    return psutil.cpu_percent(interval=1)

def get_memory_info():
    mem = psutil.virtual_memory()
    return mem.total // (1024 * 1024), mem.available // (1024 * 1024)

def send_elasticsearch_alert(titre, description):
    data = {
        "titre": titre,
        "description": description,
        "etat": "Ouvert",
        "date": time.strftime('%Y-%m-%dT%H:%M:%S')
    }
    try:
        response = requests.post(ELASTICSEARCH_URL, json=data)
        if response.status_code in [200, 201]:
            print(f"[INFO] Alerte envoyée : {titre}")
        else:
            print(f"[ERREUR] Envoi échoué ({response.status_code}) : {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"[ERREUR] Connexion Elasticsearch échouée : {e}")

from flask import request

@app.route("/fw1", methods=["GET", "POST"])
def status():
    if request.method == "POST":
        data = request.get_json()
        message = data.get("message", "")
        print(f"Message reçu dans fw1 : {message}")
        return jsonify({"success": True, "received": data})

    # GET : retourne les métriques
    mem_total, mem_available = get_memory_info()
    cpu_percent = get_cpu_usage()
    return jsonify({
        "iptables_input_rules": count_iptables_rules("INPUT"),
        "iptables_output_rules": count_iptables_rules("OUTPUT"),
        "iptables_forward_rules": count_iptables_rules("FORWARD"),
        "iptables_drop_packets": count_drop_packets(),
        "active_connections": count_active_connections(),
        "cpu_percent": cpu_percent,
        "memory_total_mb": mem_total,
        "memory_available_mb": mem_available
    })


def monitor():
    last_drop_count = 0
    last_mem_available = None
    last_input_rules = 0
    last_output_rules = 0
    last_forward_rules = 0

    while True:
        input_rules = count_iptables_rules("INPUT")
        output_rules = count_iptables_rules("OUTPUT")
        forward_rules = count_iptables_rules("FORWARD")
        drop_packets = count_drop_packets()
        active_conn = count_active_connections()
        cpu_percent = get_cpu_usage()
        mem_total, mem_available = get_memory_info()

        # Mise à jour métriques Prometheus
        iptables_input_rules_gauge.set(input_rules)
        iptables_output_rules_gauge.set(output_rules)
        iptables_forward_rules_gauge.set(forward_rules)
        iptables_drop_packets_gauge.set(drop_packets)
        conn_count_gauge.set(active_conn)
        cpu_percent_gauge.set(cpu_percent)
        mem_total_gauge.set(mem_total)
        mem_available_gauge.set(mem_available)

        # --- Détection incidents et alertes ---

        if drop_packets - last_drop_count > 100:
            send_elasticsearch_alert(
                "Spike in dropped packets",
                f"Augmentation de {drop_packets - last_drop_count} paquets bloqués détectée sur fw1"
            )
        last_drop_count = drop_packets

        if cpu_percent > 80:
            send_elasticsearch_alert(
                "High CPU usage",
                f"Utilisation CPU élevée à {cpu_percent}% sur fw1"
            )

        if mem_available < 100:
            send_elasticsearch_alert(
                "Low available memory",
                f"Moins de 100MB de mémoire disponible ({mem_available} MB) sur fw1"
            )

        if last_mem_available is not None and (last_mem_available - mem_available) > 500:
            send_elasticsearch_alert(
                "Sudden memory drop",
                f"Perte soudaine de mémoire de {last_mem_available - mem_available} MB sur fw1"
            )
        last_mem_available = mem_available

        if active_conn > 500:
            send_elasticsearch_alert(
                "Too many active connections",
                f"Nombre élevé de connexions actives : {active_conn} sur fw1"
            )

        if input_rules > 200:
            send_elasticsearch_alert(
                "High number of INPUT iptables rules",
                f"Nombre élevé de règles INPUT : {input_rules} sur fw1"
            )

        if input_rules - last_input_rules > 50:
            send_elasticsearch_alert(
                "Sudden spike in INPUT rules",
                f"Augmentation rapide des règles INPUT : +{input_rules - last_input_rules} sur fw1"
            )
        if output_rules - last_output_rules > 50:
            send_elasticsearch_alert(
                "Sudden spike in OUTPUT rules",
                f"Augmentation rapide des règles OUTPUT : +{output_rules - last_output_rules} sur fw1"
            )
        if forward_rules - last_forward_rules > 50:
            send_elasticsearch_alert(
                "Sudden spike in FORWARD rules",
                f"Augmentation rapide des règles FORWARD : +{forward_rules - last_forward_rules} sur fw1"
            )

        last_input_rules = input_rules
        last_output_rules = output_rules
        last_forward_rules = forward_rules

        time.sleep(5)

def wait_for_elasticsearch(timeout=30):
    print(f"[INFO] Vérification de la disponibilité d'Elasticsearch à {ELASTICSEARCH_HOST}...")
    for _ in range(timeout):
        try:
            r = requests.get(f"http://{ELASTICSEARCH_HOST}:9200")
            if r.status_code == 200:
                print("[INFO] Elasticsearch est accessible.")
                ensure_index_exists()
                return
        except:
            pass
        time.sleep(1)
    print("[WARNING] Elasticsearch inaccessible après 30 secondes.")

def ensure_index_exists():
    try:
        r = requests.head(f"http://{ELASTICSEARCH_HOST}:9200/{ELASTICSEARCH_INDEX}")
        if r.status_code == 404:
            print(f"[INFO] Création de l'index {ELASTICSEARCH_INDEX}")
            r_create = requests.put(f"http://{ELASTICSEARCH_HOST}:9200/{ELASTICSEARCH_INDEX}")
            if r_create.status_code not in [200, 201]:
                print(f"[ERREUR] Échec création index : {r_create.text}")
        elif r.status_code == 200:
            print(f"[INFO] Index {ELASTICSEARCH_INDEX} déjà existant.")
    except Exception as e:
        print(f"[ERREUR] Vérification index échouée : {e}")

if __name__ == "__main__":
    wait_for_elasticsearch()
    start_http_server(9150)
    threading.Thread(target=monitor, daemon=True).start()
    app.run(host="0.0.0.0", port=7050)

