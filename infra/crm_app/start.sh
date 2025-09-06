#!/bin/bash

set -e  # ⛔ Arrêter le script en cas d’erreur

echo "🛠️ Suppression de la route par défaut existante..."
ip route del default 2>/dev/null || echo "🔸 Aucune route par défaut à supprimer"

echo "🛣️ Ajout de la route par défaut vers wap (10.0.72.10)..."
ip route add default via 10.0.72.10 2>/dev/null || echo "❗ Impossible d'ajouter la route par défaut (droits insuffisants)"

echo "📜 Routes actuelles :"
ip route show

echo "⬆️ Application des migrations de la base de données..."
export FLASK_APP=/app/app.py

# Si le dossier migrations existe, on applique les migrations
if [ -d "/app/migrations" ]; then
    flask db upgrade
else
    echo "⚠️ Aucun dossier de migration trouvé. Migration ignorée."
fi

echo "🚀 Lancement de l'application Python CRM..."
exec python3 /app/app.py

