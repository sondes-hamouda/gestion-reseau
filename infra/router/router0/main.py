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
ELASTICSEARCH_URL = "http://elasticsearch:9200/router0-alerts/_doc/"

# --- Fonctions système ---
def get_ip_forwarding():
    try:
        with open("/proc/sys/net/ipv4/ip_forward", "r") as f:
            return int(f.read().strip())
    except:
        return 0

def get_nat_rule_count():
    try:
        result = subprocess.check_output("iptables -t nat -L POSTROUTING | grep -c MASQUERADE", shell=True)
        return int(result.strip())
    except:
        return 0

def get_routes():
    try:
        output = subprocess.check_output("ip route", shell=True).decode()
        return output.strip().splitlines()
    except:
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
    except:
        return []

def get_cpu_usage():
    return psutil.cpu_percent(interval=1)

def get_memory_info():
    mem = psutil.virtual_memory()
    return mem.total // (1024 * 1024), mem.available // (1024 * 1024)

def send_elasticsearch_alert(message):
    data = {
        "timestamp": time.strftime('%Y-%m-%dT%H:%M:%S'),
        "alert_message": message
    }
    try:
        r = requests.post(ELASTICSEARCH_URL, json=data)
        if r.status_code == 201:
            print(f"Alert sent to Elasticsearch: {message}")
        else:
            print(f"Failed to send alert, status code: {r.status_code}")
    except Exception as e:
        print(f"Exception sending alert to Elasticsearch: {e}")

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
        ip_forwarding_gauge.set(get_ip_forwarding())
        nat_rules_gauge.set(get_nat_rule_count())
        route_count_gauge.set(len(get_routes()))

        cpu_percent = get_cpu_usage()
        cpu_percent_gauge.set(cpu_percent)

        mem_total, mem_available = get_memory_info()
        mem_total_gauge.set(mem_total)
        mem_available_gauge.set(mem_available)

        # Alertes
        if cpu_percent > 80:
            send_elasticsearch_alert(f"High CPU usage detected: {cpu_percent}%")
        if mem_available < 100:
            send_elasticsearch_alert(f"Low available memory detected: {mem_available} MB")

        time.sleep(5)

# --- Initialisation du forwarding, NAT, routes (si besoin) ---
def enable_ip_forwarding():
    subprocess.run("echo 1 > /proc/sys/net/ipv4/ip_forward", shell=True, check=True)

def setup_nat():
    subprocess.run("iptables -t nat -F", shell=True, check=True)
    subprocess.run("iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE", shell=True, check=True)

def add_static_routes():
    subprocess.run("ip route add 10.0.0.0/24 via 10.0.0.2 dev eth1", shell=True, check=True)
   

if __name__ == "__main__":
    # Config réseau de base
    enable_ip_forwarding()
    setup_nat()
    add_static_routes()

    # Démarre l’exporter Prometheus sur le port 9152
    start_http_server(9152)

    # Lance thread de surveillance et alertes
    threading.Thread(target=monitor, daemon=True).start()

    # Lance API Flask
    app.run(host="0.0.0.0", port=7052)

