FROM python:3.11-slim

# Installation des dépendances système, incluant netcat
RUN apt-get update && apt-get install -y \
    iputils-ping \
    iproute2 \
    iptables \
    keepalived \
    curl \
    procps \
    netcat-openbsd \
 && apt-get clean && rm -rf /var/lib/apt/lists/*


# Création du dossier de l'application
WORKDIR /app

# Copie des fichiers dans le conteneur
COPY main.py /app/
COPY entrypoint.sh /app/
COPY keepalived.conf /etc/keepalived/keepalived.conf

# Rendre les scripts exécutables
RUN chmod +x /app/entrypoint.sh

# Installation des dépendances Python, dont psutil
RUN pip install flask prometheus_client requests psutil

# Exposition des ports pour Flask et Prometheus
EXPOSE 7005 9121

# Démarrage du conteneur
CMD ["/app/entrypoint.sh"]

