FROM python:3.11-slim

# Installer les dépendances système nécessaires
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    python3-dev \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

# Définir le répertoire de travail
WORKDIR /app
RUN mkdir -p /app/logs
# Copier les fichiers de dépendances
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier l'ensemble du code
COPY . .

# Donner les permissions d’exécution à start.sh
RUN chmod +x /app/start.sh

# Exposer le port 5030 (ton appli écoute dessus ?)
EXPOSE 5040

# Lancer l'application via le script start.sh
CMD ["/app/start.sh"]

