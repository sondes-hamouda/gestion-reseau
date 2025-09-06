# Utilise l'image officielle Python
FROM python:3.11-slim
# Installer gcc et iproute2 pour la commande ip
RUN apt-get update && apt-get install -y --no-install-recommends gcc iproute2 && rm -rf /var/lib/apt/lists/*
# Définir le répertoire de travail
WORKDIR /app

# Copier les fichiers nécessaires
COPY . /app

RUN  pip install --no-cache-dir scikit-learn==1.3.2 \
 && pip install --no-cache-dir -r requirements.txt

# Copier et rendre exécutable le script de démarrage
COPY start.sh /start.sh
RUN chmod +x /start.sh
# Exposer le port Flask
EXPOSE 5050

# Utiliser le script de démarrage
CMD ["/start.sh"]
