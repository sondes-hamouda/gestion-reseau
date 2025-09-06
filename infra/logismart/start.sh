#!/bin/bash

echo "🛠️ Suppression de la route par défaut existante..."
ip route del default || echo "Aucune route par défaut à supprimer"

echo "🛣️ Ajout de la route par défaut vers wap (10.0.50.10)..."
ip route add default via 10.0.50.10

echo "📜 Routes actuelles :"
ip route show

echo "🚀 Lancement de l'application Python RH..."
python3 /app/app.py

