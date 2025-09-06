#!/bin/bash

echo "Configuration de la route par défaut via sw-core2 (10.0.21.10)"

# Supprime d'abord toute route par défaut existante pour éviter "File exists"
ip route del default 2>/dev/null || true

# Ajoute la nouvelle route par défaut
ip route add default via 10.0.21.10
echo "Démarrage du simulateur PC3"
python /app/pc3_simulator.py
