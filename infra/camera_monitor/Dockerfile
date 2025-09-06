# --- Image de base ---
FROM python:3.11-slim

# --- Variables d'environnement ---
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# --- Installation des dépendances système ---
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        cmake \
        ffmpeg \
        libsm6 \
        libxext6 \
        libgl1 \
        wget \
        git \
        curl && \
    apt-get clean && rm -rf /var/lib/apt/lists/*


# --- Création du répertoire de travail ---
WORKDIR /app

# --- Copier les fichiers requirements et le code ---
COPY requirements.txt .
COPY . .

# --- Installer les dépendances Python ---
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# --- Créer le dossier vidéos ---
RUN mkdir -p /videos

# --- Ports exposés ---
EXPOSE 7058  
EXPOSE 9158 

# --- Lancement de l'application ---
CMD start.sh

