from flask import Flask, jsonify
from prometheus_client import start_http_server, Gauge
import psutil
import time
import threading
import os
import requests

app = Flask(__name__)

# Gauges Prometheus
port_rx_bytes_gauge = Gauge('switch_port_rx_bytes', 'Bytes received on switch port', ['port'])
port_tx_bytes_gauge = Gauge('switch_port_tx_bytes', 'Bytes transmitted on switch port', ['port'])
port_rx_errors_gauge = Gauge('switch_port_rx_errors', 'Receive errors on switch port', ['port'])
port_tx_errors_gauge = Gauge('switch_port_tx_errors', 'Transmit errors on switch port', ['port'])
port_oper_status_gauge = Gauge('switch_port_oper_status', 'Operational status of switch port (1=up,0=down)', ['port'])

# Config Elasticsearch
ELASTICSEARCH_STATS_URL = "http://elasticsearch:9200/sw-core1-stats/_doc/"
ELASTICSEARCH_ALERT_URL = "http://elasticsearch:9200/sw-core1-alerts/_doc/"

# Seuils configurables
ERROR_THRESHOLD_ABS = 100
ERROR_THRESHOLD_RATIO = 0.01  # 1%
SATURATION_THRESHOLD_BYTES_PER_5S = 50 * 1024 * 1024  # 50 Mo en 5 secondes
INACTIVITY_TIME_SEC = 60  # 1 minute d’inactivité

# Stockage des valeurs précédentes pour détection des variations
previous_stats = {}
last_activity_time = {}

def get_interfaces():
    return [iface for iface in psutil.net_if_stats().keys() if iface != 'lo']

def get_interface_stats(iface):
    stats_path = f'/sys/class/net/{iface}/statistics'
    stats = {}
    try:
        with open(os.path.join(stats_path, 'rx_bytes')) as f:
            stats['rx_bytes'] = int(f.read())
        with open(os.path.join(stats_path, 'tx_bytes')) as f:
            stats['tx_bytes'] = int(f.read())
        with open(os.path.join(stats_path, 'rx_errors')) as f:
            stats['rx_errors'] = int(f.read())
        with open(os.path.join(stats_path, 'tx_errors')) as f:
            stats['tx_errors'] = int(f.read())
        with open(os.path.join(stats_path, 'rx_dropped')) as f:
            stats['rx_dropped'] = int(f.read())
        with open(os.path.join(stats_path, 'tx_dropped')) as f:
            stats['tx_dropped'] = int(f.read())
        with open(os.path.join(stats_path, 'collisions')) as f:
            stats['collisions'] = int(f.read())
    except Exception as e:
        print(f"Erreur lecture stats interface {iface}: {e}")
    return stats

def get_oper_status(iface):
    try:
        stat = psutil.net_if_stats()[iface]
        return 1 if stat.isup else 0
    except:
        return 0

def send_elasticsearch_stats(data):
    try:
        r = requests.post(ELASTICSEARCH_STATS_URL, json=data)
        if r.status_code in (200, 201):
            print("Stats envoyées à Elasticsearch")
        else:
            print(f"Erreur Elasticsearch (stats): {r.status_code} - {r.text}")
    except Exception as e:
        print(f"Exception lors de l'envoi des stats: {e}")

def send_elasticsearch_alert(message, interface):
    data = {
        "titre": f"Alerte sur {interface}",
        "description": message,
        "etat": "Ouvert",
        "date": time.strftime('%Y-%m-%dT%H:%M:%S')
    }
    try:
        r = requests.post(ELASTICSEARCH_ALERT_URL, json=data)
        if r.status_code in (200, 201):
            print(f"Alerte envoyée : {message}")
        else:
            print(f"Échec envoi alerte: {r.status_code} - {r.text}")
    except Exception as e:
        print(f"Exception envoi alerte: {e}")

@app.route("/sw-core1")
def switch_status():
    interfaces = get_interfaces()
    result = {}
    for iface in interfaces:
        stats = get_interface_stats(iface)
        oper = get_oper_status(iface)
        result[iface] = {
            "rx_bytes": stats.get("rx_bytes", 0),
            "tx_bytes": stats.get("tx_bytes", 0),
            "rx_errors": stats.get("rx_errors", 0),
            "tx_errors": stats.get("tx_errors", 0),
            "oper_status": oper
        }
    return jsonify(result)

def monitor():
    global previous_stats, last_activity_time
    while True:
        interfaces = get_interfaces()
        timestamp = time.strftime('%Y-%m-%dT%H:%M:%S')
        doc = {"timestamp": timestamp, "ports": {}}

        for iface in interfaces:
            stats = get_interface_stats(iface)
            oper = get_oper_status(iface)

            # Prometheus metrics
            port_rx_bytes_gauge.labels(port=iface).set(stats.get("rx_bytes", 0))
            port_tx_bytes_gauge.labels(port=iface).set(stats.get("tx_bytes", 0))
            port_rx_errors_gauge.labels(port=iface).set(stats.get("rx_errors", 0))
            port_tx_errors_gauge.labels(port=iface).set(stats.get("tx_errors", 0))
            port_oper_status_gauge.labels(port=iface).set(oper)

            # Build stats doc
            doc["ports"][iface] = {
                "rx_bytes": stats.get("rx_bytes", 0),
                "tx_bytes": stats.get("tx_bytes", 0),
                "rx_errors": stats.get("rx_errors", 0),
                "tx_errors": stats.get("tx_errors", 0),
                "rx_dropped": stats.get("rx_dropped", 0),
                "tx_dropped": stats.get("tx_dropped", 0),
                "collisions": stats.get("collisions", 0),
                "oper_status": oper
            }

            # --- Gestion incidents ---

            # 1) Interface DOWN
            if oper == 0:
                send_elasticsearch_alert(f"Interface {iface} est DOWN", iface)

            # 2) Erreurs absolues élevées
            if stats.get("rx_errors", 0) > ERROR_THRESHOLD_ABS or stats.get("tx_errors", 0) > ERROR_THRESHOLD_ABS:
                send_elasticsearch_alert(
                    f"Erreurs élevées détectées sur {iface} : RX={stats.get('rx_errors')} / TX={stats.get('tx_errors')}",
                    iface
                )

            # 3) Erreurs relatives (taux d’erreur > 1%)
            prev = previous_stats.get(iface)
            if prev:
                rx_errors_delta = stats.get("rx_errors", 0) - prev.get("rx_errors", 0)
                tx_errors_delta = stats.get("tx_errors", 0) - prev.get("tx_errors", 0)
                rx_bytes_delta = stats.get("rx_bytes", 0) - prev.get("rx_bytes", 0)
                tx_bytes_delta = stats.get("tx_bytes", 0) - prev.get("tx_bytes", 0)

                rx_error_ratio = (rx_errors_delta / rx_bytes_delta) if rx_bytes_delta > 0 else 0
                tx_error_ratio = (tx_errors_delta / tx_bytes_delta) if tx_bytes_delta > 0 else 0

                if rx_error_ratio > ERROR_THRESHOLD_RATIO:
                    send_elasticsearch_alert(
                        f"Taux d'erreurs RX élevé sur {iface}: {rx_error_ratio:.2%} erreurs par byte",
                        iface
                    )
                if tx_error_ratio > ERROR_THRESHOLD_RATIO:
                    send_elasticsearch_alert(
                        f"Taux d'erreurs TX élevé sur {iface}: {tx_error_ratio:.2%} erreurs par byte",
                        iface
                    )

                # 4) Saturation trafic (augmentation rapide)
                if rx_bytes_delta > SATURATION_THRESHOLD_BYTES_PER_5S:
                    send_elasticsearch_alert(
                        f"Saturation trafic RX détectée sur {iface} : +{rx_bytes_delta / (1024*1024):.1f} Mo en 5s",
                        iface
                    )
                if tx_bytes_delta > SATURATION_THRESHOLD_BYTES_PER_5S:
                    send_elasticsearch_alert(
                        f"Saturation trafic TX détectée sur {iface} : +{tx_bytes_delta / (1024*1024):.1f} Mo en 5s",
                        iface
                    )

                # 5) Inactivité prolongée
                if rx_bytes_delta > 0 or tx_bytes_delta > 0:
                    last_activity_time[iface] = time.time()
                else:
                    last_seen = last_activity_time.get(iface, 0)
                    if time.time() - last_seen > INACTIVITY_TIME_SEC:
                        send_elasticsearch_alert(
                            f"Inactivité prolongée détectée sur {iface} depuis plus de {INACTIVITY_TIME_SEC} secondes",
                            iface
                        )
                        last_activity_time[iface] = time.time()  # reset pour éviter spam

                # 6) Paquets dropped élevés
                rx_dropped_delta = stats.get("rx_dropped", 0) - prev.get("rx_dropped", 0)
                tx_dropped_delta = stats.get("tx_dropped", 0) - prev.get("tx_dropped", 0)
                if rx_dropped_delta > ERROR_THRESHOLD_ABS:
                    send_elasticsearch_alert(
                        f"Paquets RX dropped élevés détectés sur {iface} : +{rx_dropped_delta}",
                        iface
                    )
                if tx_dropped_delta > ERROR_THRESHOLD_ABS:
                    send_elasticsearch_alert(
                        f"Paquets TX dropped élevés détectés sur {iface} : +{tx_dropped_delta}",
                        iface
                    )

                # 7) Collisions élevées
                collisions_delta = stats.get("collisions", 0) - prev.get("collisions", 0)
                if collisions_delta > ERROR_THRESHOLD_ABS:
                    send_elasticsearch_alert(
                        f"Collisions détectées sur {iface} : +{collisions_delta}",
                        iface
                    )

            # Met à jour les stats précédentes
            previous_stats[iface] = stats

        # Envoi des stats vers Elasticsearch
        send_elasticsearch_stats(doc)

        time.sleep(5)

if __name__ == "__main__":
    start_http_server(9121)
    threading.Thread(target=monitor, daemon=True).start()
    app.run(host="0.0.0.0", port=7005)

