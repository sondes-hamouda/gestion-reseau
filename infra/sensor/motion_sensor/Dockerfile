# Utiliser une image légère Python avec OpenCV préinstallé
FROM python:3.11-slim

# Installation des dépendances système nécessaires (OpenCV, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*


# Définir le répertoire de travail
WORKDIR /app

# Copier les fichiers requirements et la vidéo
COPY requirements.txt .
COPY video_test.mp4 .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Copier le script python
COPY motion_sensor.py .

# Exposer le port Prometheus
EXPOSE 9147
EXPOSE 7047

# Commande pour lancer le script
CMD ["python", "motion_sensor.py"]

