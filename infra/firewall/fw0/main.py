from flask import Flask, jsonify
from prometheus_client import start_http_server, Gauge
import subprocess
import time
import threading
import psutil
import requests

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
ELASTICSEARCH_URL = "http://elasticsearch:9200/fw0-alerts/_doc/"

def run_cmd(cmd):
    try:
        return subprocess.check_output(cmd, shell=True).decode()
    except Exception as e:
        print(f"Command failed: {cmd}\nError: {e}")
        return ""

def count_iptables_rules(chain):
    output = run_cmd(f"iptables -L {chain} -v -n")
    lines = output.strip().splitlines()
    return max(0, len(lines) - 2)  # retire l'en-tête

def count_drop_packets():
    total = 0
    for chain in ["INPUT", "OUTPUT", "FORWARD"]:
        output = run_cmd(f"iptables -L {chain} -v -n")
        lines = output.strip().splitlines()[2:]
        for line in lines:
            if "DROP" in line:
                parts = line.split()
                if parts[0].isdigit():
                    total += int(parts[0])
    return total

def count_active_connections():
    output = run_cmd("netstat -tun | grep ESTABLISHED | wc -l")
    return int(output.strip()) if output.strip().isdigit() else 0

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
        r = requests.post(ELASTICSEARCH_URL, json=data)
        if r.status_code in (200, 201):
            print(f"[ALERT] {titre} - {description}")
        else:
            print(f"[ERROR] Failed to send alert, status: {r.status_code}, response: {r.text}")
    except Exception as e:
        print(f"[EXCEPTION] Sending alert to Elasticsearch: {e}")

@app.route("/fw0")
def status():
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

        # Mise à jour des métriques Prometheus
        iptables_input_rules_gauge.set(input_rules)
        iptables_output_rules_gauge.set(output_rules)
        iptables_forward_rules_gauge.set(forward_rules)
        iptables_drop_packets_gauge.set(drop_packets)
        conn_count_gauge.set(active_conn)
        cpu_percent_gauge.set(cpu_percent)
        mem_total_gauge.set(mem_total)
        mem_available_gauge.set(mem_available)

        # --- DÉTECTION D'INCIDENTS ---

        # 1. Spike de paquets DROP
        if drop_packets - last_drop_count > 100:
            send_elasticsearch_alert(
                "Spike in dropped packets",
                f"Augmentation de {drop_packets - last_drop_count} paquets bloqués détectée sur fw0"
            )
        last_drop_count = drop_packets

        # 2. CPU élevé (>80%)
        if cpu_percent > 80:
            send_elasticsearch_alert(
                "CPU usage high",
                f"Utilisation CPU élevée à {cpu_percent}% sur fw0"
            )

        # 3. Mémoire faible (<100 MB dispo)
        if mem_available < 100:
            send_elasticsearch_alert(
                "Low memory available",
                f"Moins de 100MB de mémoire disponible ({mem_available} MB) sur fw0"
            )

        # 4. Chute soudaine de mémoire (>500MB perdu en 5 sec)
        if last_mem_available is not None and (last_mem_available - mem_available) > 500:
            send_elasticsearch_alert(
                "Memory drop sudden",
                f"Perte soudaine de mémoire de {last_mem_available - mem_available} MB sur fw0"
            )
        last_mem_available = mem_available

        # 5. Trop de connexions actives (>500)
        if active_conn > 500:
            send_elasticsearch_alert(
                "Too many active connections",
                f"Nombre élevé de connexions actives : {active_conn} sur fw0"
            )

        # 6. Trop de règles INPUT (>200)
        if input_rules > 200:
            send_elasticsearch_alert(
                "High number of INPUT iptables rules",
                f"Nombre élevé de règles INPUT : {input_rules} sur fw0"
            )

        # 7. Augmentation soudaine de règles INPUT (>50)
        if input_rules - last_input_rules > 50:
            send_elasticsearch_alert(
                "Sudden spike in INPUT rules",
                f"Augmentation rapide des règles INPUT : +{input_rules - last_input_rules} sur fw0"
            )
        # 8. Augmentation soudaine de règles OUTPUT (>50)
        if output_rules - last_output_rules > 50:
            send_elasticsearch_alert(
                "Sudden spike in OUTPUT rules",
                f"Augmentation rapide des règles OUTPUT : +{output_rules - last_output_rules} sur fw0"
            )
        # 9. Augmentation soudaine de règles FORWARD (>50)
        if forward_rules - last_forward_rules > 50:
            send_elasticsearch_alert(
                "Sudden spike in FORWARD rules",
                f"Augmentation rapide des règles FORWARD : +{forward_rules - last_forward_rules} sur fw0"
            )

        last_input_rules = input_rules
        last_output_rules = output_rules
        last_forward_rules = forward_rules

        time.sleep(5)

if __name__ == "__main__":
    start_http_server(9149)
    threading.Thread(target=monitor, daemon=True).start()
    app.run(host="0.0.0.0", port=7049)

