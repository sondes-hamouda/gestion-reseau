#!/bin/bash

echo "🛠️ Suppression de la route par défaut existante..."
ip route del default 2>/dev/null || echo "Aucune route par défaut à supprimer"

echo "🛣️ Ajout de la route par défaut vers wap (10.0.80.10)..."
ip route add default via 10.0.80.10 2>/dev/null || echo "Impossible d'ajouter la route par défaut (droits insuffisants)"

echo "📜 Routes actuelles :"
ip route show

echo "⬆️ Application des migrations de la base de données..."
export FLASK_APP=/app/run.py
export FLASK_ENV=development
flask db upgrade

echo "🚀 Lancement de l'application Python RH sur le port 5030..."
exec flask run --host=0.0.0.0 --port=5040

