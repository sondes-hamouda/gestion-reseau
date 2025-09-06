#!/bin/bash

echo "✅ Activation du routage IP..."
sysctl -w net.ipv4.ip_forward=1

echo "✅ Configuration des règles iptables..."
iptables -P FORWARD ACCEPT

echo "✅ Configuration de la route par défaut via fw2 (10.0.20.10)..."

# Supprimer l'ancienne route par défaut (probablement via 172.20.0.1)
ip route del default 2>/dev/null || true

# Ajouter la nouvelle route par défaut via le pare-feu fw2
ip route add default via 10.0.20.10

echo "✅ Interfaces actives :"
ip -brief addr

echo "✅ Table de routage actuelle :"
ip route

# Lancer Keepalived si nécessaire
if [ -f /etc/keepalived/keepalived.conf ]; then
  echo "🔁 Démarrage de Keepalived..."
  keepalived -n -l -f /etc/keepalived/keepalived.conf &
else
  echo "ℹ️ Aucun fichier Keepalived trouvé, démarrage ignoré"
fi

# Lancer le switch Python (ou autre logique)
echo "🚀 Démarrage du switch Python..."
exec python3 /app/main.py

