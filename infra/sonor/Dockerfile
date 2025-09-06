# Utiliser une image Python officielle légère
FROM python:3.10-slim

# Installer les dépendances système nécessaires pour playsound (et ffplay pour lecture audio)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Créer un dossier de travail
WORKDIR /app

# Copier le fichier requirements.txt et installer les dépendances Python
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copier le code et le fichier audio dans le container
COPY . .

# Exposer le port Flask (7045) et Prometheus (9145)
EXPOSE 7045 9145

# Commande de démarrage
CMD ["python", "sonor.py"]

