#!/bin/sh

# 1. Activer le forwarding IP
echo 1 > /proc/sys/net/ipv4/ip_forward

# 2. Réinitialiser les règles iptables
iptables -F
iptables -X
iptables -t nat -F
iptables -t nat -X

# 3. Politiques par défaut : tout est autorisé sauf FORWARD
iptables -P INPUT ACCEPT
iptables -P OUTPUT ACCEPT
iptables -P FORWARD DROP

# 4. Autoriser le loopback
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# 5. Autoriser les connexions déjà établies
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# 6. Autoriser le ping (ICMP)
iptables -A INPUT -p icmp -j ACCEPT
iptables -A OUTPUT -p icmp -j ACCEPT

# 7. Autoriser la communication avec le routeur r1 (10.0.2.10)
iptables -A INPUT -s 10.0.2.10 -j ACCEPT
iptables -A OUTPUT -d 10.0.2.10 -j ACCEPT

# 8. Autoriser les flux nécessaires vers sw_core1 (10.0.20.0/24)
iptables -A FORWARD -i eth0 -o eth2 -d 10.0.20.0/24 -j ACCEPT
iptables -A FORWARD -i eth2 -o eth0 -s 10.0.20.0/24 -j ACCEPT
# 9. Autoriser le forwarding entre fw1 et Elasticsearch (172.20.0.0/24)
iptables -A FORWARD -i eth1 -o eth1 -s 172.20.0.0/24 -d 172.20.0.0/24 -j ACCEPT

# 9. Refuser les paquets suspects (protection simple contre virus/scans)
# Bloquer les paquets invalides
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP
iptables -A FORWARD -m conntrack --ctstate INVALID -j DROP

# Bloquer les paquets avec adresse source privée sur l'interface externe (anti-spoof)
#iptables -A INPUT -s 10.0.0.0/8 -i eth0 -j DROP
# Supprime d'abord toute route par défaut existante pour éviter "File exists"
ip route del default 2>/dev/null || true
# 10. Définir la route par défaut (vers le routeur r1)
ip route add default via 10.0.2.10 dev eth0

# 11. Lancer le monitoring ou les scripts
python3 /app/main.py &

# 12. Garder le conteneur actif
tail -f /dev/null

