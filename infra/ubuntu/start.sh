#!/bin/bash

echo "Configuration de la route par défaut via sw-core2 (10.0.22.10)"

# Supprime d'abord toute route par défaut existante pour éviter "File exists"
ip route del default 2>/dev/null || true

# Ajoute la nouvelle route par défaut
ip route add default via 10.0.22.10

echo "Lancement de l'application Ubuntu"
python /app/app.py

