# Dockerfile pour le serveur api_collector

FROM python:3.10-slim

# Installer les dépendances système nécessaires
RUN apt-get update && apt-get install -y build-essential && apt-get clean

# Définir le répertoire de travail
WORKDIR /app

# Copier les fichiers de l'application
COPY app.py /app/app.py
COPY requirements.txt /app/requirements.txt

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Exposer le port utilisé par Flask
EXPOSE 7040
EXPOSE 9147 

# Lancer l'application Flask
CMD ["python", "app.py"]

