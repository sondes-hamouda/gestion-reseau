#!/bin/bash

echo "🚀 Démarrage de la configuration du routeur R3..."

# Activer le routage IP
echo 1 > /proc/sys/net/ipv4/ip_forward

# Politique par défaut : bloquer tout forwarding
iptables -P FORWARD DROP

# Autoriser le trafic loopback
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# Autoriser connexions établies et connexions relatives (retours)
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# Autoriser trafic initié bidirectionnel entre API Collector et Caméra
iptables -A FORWARD -s 10.0.32.2 -d 10.0.30.2 -j ACCEPT
iptables -A FORWARD -s 10.0.30.2 -d 10.0.32.2 -j ACCEPT

# Autoriser trafic initié bidirectionnel entre API Collector et Capteur de mouvement
iptables -A FORWARD -s 10.0.32.2 -d 10.0.31.2 -j ACCEPT
iptables -A FORWARD -s 10.0.31.2 -d 10.0.32.2 -j ACCEPT

# Autoriser trafic initié bidirectionnel entre API Collector et Sonnette
iptables -A FORWARD -s 10.0.32.2 -d 10.0.33.2 -j ACCEPT
iptables -A FORWARD -s 10.0.33.2 -d 10.0.32.2 -j ACCEPT

# Autoriser accès métriques Prometheus (port 9146) sur monitor-net
iptables -A INPUT -s 172.20.0.0/16 -p tcp --dport 9146 -j ACCEPT
iptables -A FORWARD -s 172.20.0.0/16 -j ACCEPT

# Supprimer route par défaut existante (ignore erreur si pas présente)
ip route del default 2>/dev/null || true

# Ajouter nouvelle route par défaut via passerelle R3 (adapter si besoin)
ip route add default via 10.0.23.10

echo "✅ Configuration iptables terminée."

# (Optionnel) Afficher règles iptables actuelles
iptables -L -v

echo "🛣️ Routage activé, R3 prêt."

# Lancer script python en arrière-plan (sinon bloquant)
python3 /app/r3_energy.py &

# Garder le container vivant
tail -f /dev/null

