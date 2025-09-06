FROM python:3.11-slim

# Installer les paquets nécessaires
# Installer les paquets nécessaires, y compris tcpdump
RUN apt-get update && apt-get install -y \
    iproute2 \
    iptables \
    keepalived \
    net-tools \
    procps \
    curl \
    iputils-ping \
    tcpdump \
    && rm -rf /var/lib/apt/lists/*


# Créer le dossier de travail
WORKDIR /app

# Copier les fichiers de l'application
COPY main.py .
COPY startup.sh .
COPY keepalived.conf /etc/keepalived/keepalived.conf
COPY requirements.txt .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Rendre le script shell exécutable
RUN chmod +x /app/startup.sh

# Lancer le tout
CMD ["sh", "-c", "keepalived && /app/startup.sh && python /app/main.py"]

