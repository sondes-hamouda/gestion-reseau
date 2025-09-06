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

# 7. Autoriser la communication avec le routeur r0 (10.0.0.10)
iptables -A INPUT -s 10.0.0.10 -j ACCEPT
iptables -A OUTPUT -d 10.0.0.10 -j ACCEPT

# 8. Autoriser les flux nécessaires vers  (10.0.40.0/24)
iptables -A FORWARD -i eth0 -o eth2 -d 10.0.40.0/24 -j ACCEPT
iptables -A FORWARD -i eth2 -o eth0 -s 10.0.40.0/24 -j ACCEPT

# 9. Refuser les paquets suspects (protection simple contre virus/scans)
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP
iptables -A FORWARD -m conntrack --ctstate INVALID -j DROP

# 10. Bloquer le spoofing IP : refuser les paquets avec adresse source privée sur interface externe eth0
iptables -A INPUT -s 10.0.0.0/8 -i eth0 -j DROP

ip route del default 2>/dev/null || true

# Ajoute la nouvelle route par défaut
ip route add default via 10.0.0.10
# 12. Lancer le monitoring ou les scripts (exemple)
python3 /app/main.py &

# 13. Garder le conteneur actif
tail -f /dev/null

