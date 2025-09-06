FROM python:3.11-slim

# Empêcher la création de fichiers .pyc et activer les logs non bufferisés
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Définir le dossier de travail
WORKDIR /app

# Installer gcc, iproute2, et iputils-ping
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    iproute2 \
    iputils-ping \
    && rm -rf /var/lib/apt/lists/*

# Copier requirements.txt et installer les dépendances Python
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copier tout le code source de l'application
COPY . /app

# Copier et rendre exécutable le script de démarrage
COPY start.sh /start.sh
RUN chmod +x /start.sh

# Exposer les ports Flask (7042) et Prometheus (8001)
EXPOSE 7042 8001

# Lancer l'application via le script
CMD ["/start.sh"]

