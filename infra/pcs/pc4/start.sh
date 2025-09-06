#!/bin/bash

echo "Configuration de la route par défaut via sw-core1 (IP 10.0.89.20  )"
# Supprime d'abord toute route par défaut existante pour éviter "File exists"
ip route del default 2>/dev/null || true

# Ajoute la nouvelle route par défaut

ip route add default via 10.0.89.20  

echo "Démarrage du simulateur PC1"
python /app/pc1_simulator.py
