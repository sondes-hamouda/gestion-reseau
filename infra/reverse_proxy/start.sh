#!/bin/sh
set -e

echo "🛠️  Configuration de Nginx en cours..."

# Appliquer les bonnes permissions sur les fichiers de configuration
chmod 644 /etc/nginx/conf.d/* || {
  echo "❌ Échec de l'application des permissions"
  exit 1
}

# Afficher le contenu du dossier de configuration
echo "📁 Contenu de /etc/nginx/conf.d/ :"
ls -l /etc/nginx/conf.d/

# Supprimer l'ancienne route par défaut, ignorer l'erreur si elle n'existe pas
ip route del default 2>/dev/null || echo "ℹ️  Aucune route par défaut à supprimer"

# Ajouter une nouvelle route par défaut si elle n'existe pas déjà
if ! ip route | grep -q "^default via 10.0.40.10"; then
    echo "🌐 Ajout de la passerelle par défaut vers 10.0.40.10"
    ip route add default via 10.0.40.10 || {
      echo "❌ Échec de l'ajout de la passerelle"
      exit 1
    }
else
    echo "✅ Passerelle par défaut déjà configurée"
fi

# Démarrer Nginx
echo "🚀 Démarrage de Nginx..."
exec nginx -g "daemon off;"

