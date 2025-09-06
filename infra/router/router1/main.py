from flask import Flask, jsonify
from prometheus_client import start_http_server, Gauge
import subprocess
import re
import time
import threading
import requests
import psutil

app = Flask(__name__)

# --- Métriques Prometheus ---
ip_forwarding_gauge = Gauge('ip_forwarding', 'IP forwarding status (1=enabled)')
nat_rules_gauge = Gauge('nat_rules_count', 'Number of NAT rules')
route_count_gauge = Gauge('route_count', 'Number of active routes')
cpu_percent_gauge = Gauge('cpu_percent', 'CPU usage percent')
mem_total_gauge = Gauge('memory_total_mb', 'Total memory in MB')
mem_available_gauge = Gauge('memory_available_mb', 'Available memory in MB')

# --- Config Elasticsearch ---
ELASTICSEARCH_URL = "http://elasticsearch:9200/router-alerts/_doc/"

# --- Fonctions système ---
def get_ip_forwarding():
    try:
        with open("/proc/sys/net/ipv4/ip_forward", "r") as f:
            return int(f.read().strip())
    except Exception as e:
        print(f"Erreur lecture ip_forwarding: {e}")
        return 0

def get_nat_rule_count():
    try:
        result = subprocess.check_output("iptables -t nat -L POSTROUTING | grep -c MASQUERADE", shell=True)
        return int(result.strip())
    except Exception as e:
        print(f"Erreur lecture règles NAT: {e}")
        return 0

def get_routes():
    try:
        output = subprocess.check_output("ip route", shell=True).decode()
        return output.strip().splitlines()
    except Exception as e:
        print(f"Erreur lecture routes: {e}")
        return []

def get_interfaces():
    try:
        output = subprocess.check_output("ip -br addr", shell=True).decode()
        interfaces = []
        for line in output.strip().splitlines():
            parts = re.split(r'\s+', line)
            if len(parts) >= 3:
                interfaces.append({
                    "interface": parts[0],
                    "state": parts[1],
                    "ip_addresses": parts[2:]
                })
        return interfaces
    except Exception as e:
        print(f"Erreur lecture interfaces: {e}")
        return []

def get_cpu_usage():
    try:
        return psutil.cpu_percent(interval=1)
    except Exception as e:
        print(f"Erreur lecture CPU: {e}")
        return 0

def get_memory_info():
    try:
        mem = psutil.virtual_memory()
        return mem.total // (1024 * 1024), mem.available // (1024 * 1024)
    except Exception as e:
        print(f"Erreur lecture mémoire: {e}")
        return 0, 0

def send_elasticsearch_alert(message, titre="Alerte système"):
    data = {
        "titre": titre,
        "description": message,
        "etat": "Ouvert",
        "date": time.strftime('%Y-%m-%dT%H:%M:%S')
    }
    try:
        r = requests.post(ELASTICSEARCH_URL, json=data)
        if r.status_code in (200, 201):
            print(f"Alerte envoyée : {message}")
        else:
            print(f"Échec envoi alerte: {r.status_code} - {r.text}")
    except Exception as e:
        print(f"Exception envoi alerte: {e}")

# --- API Flask ---
@app.route("/status")
def status():
    mem_total, mem_available = get_memory_info()
    cpu_percent = get_cpu_usage()
    return jsonify({
        "ip_forwarding": get_ip_forwarding(),
        "nat_rules": get_nat_rule_count(),
        "route_count": len(get_routes()),
        "routes": get_routes(),
        "interfaces": get_interfaces(),
        "cpu_percent": cpu_percent,
        "memory_total_mb": mem_total,
        "memory_available_mb": mem_available
    })

# --- Mise à jour métriques et surveillance ---
def monitor():
    while True:
        ip_forwarding = get_ip_forwarding()
        nat_rules = get_nat_rule_count()
        routes = get_routes()
        interfaces = get_interfaces()
        cpu_percent = get_cpu_usage()
        mem_total, mem_available = get_memory_info()

        ip_forwarding_gauge.set(ip_forwarding)
        nat_rules_gauge.set(nat_rules)
        route_count_gauge.set(len(routes))
        cpu_percent_gauge.set(cpu_percent)
        mem_total_gauge.set(mem_total)
        mem_available_gauge.set(mem_available)

        # Alertes CPU / mémoire existantes
        if cpu_percent > 80:
            send_elasticsearch_alert(f"Usage CPU élevé détecté : {cpu_percent} %", "CPU élevé")

        if mem_available < 100:
            send_elasticsearch_alert(f"Mémoire disponible faible : {mem_available} MB", "Mémoire faible")

        # Nouvelles alertes ajoutées
        if ip_forwarding == 0:
            send_elasticsearch_alert("IP forwarding est désactivé sur le routeur", "IP forwarding désactivé")

        if nat_rules < 1:
            send_elasticsearch_alert(f"Nombre de règles NAT anormalement bas : {nat_rules}", "Règles NAT anormales")

        if len(routes) == 0:
            send_elasticsearch_alert("Aucune route active détectée sur le routeur", "Routes absentes")

        for iface in interfaces:
            state = iface.get("state", "").lower()
            ips = iface.get("ip_addresses", [])
            name = iface.get("interface", "inconnue")
            if state != "up":
                send_elasticsearch_alert(f"Interface {name} est DOWN", f"Interface {name} DOWN")
            if not ips:
                send_elasticsearch_alert(f"Interface {name} n’a pas d’adresse IP assignée", f"Interface {name} sans IP")

        if cpu_percent < 1:
            send_elasticsearch_alert("Usage CPU anormalement faible, vérifier le système", "CPU anormal")

        if mem_total < 100:
            send_elasticsearch_alert(f"Mémoire totale très faible : {mem_total} MB", "Mémoire totale faible")

        time.sleep(5)

if __name__ == "__main__":
    # Démarre l’exporter Prometheus sur le port 9151
    start_http_server(9151)

    # Lance thread de surveillance et alertes
    threading.Thread(target=monitor, daemon=True).start()

    # Lance API Flask
    app.run(host="0.0.0.0", port=7051)

