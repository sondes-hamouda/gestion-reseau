FROM python:3.11-slim

# Installation des dépendances système
RUN apt-get update && apt-get install -y \
    iputils-ping \
    iproute2 \
    iptables \
    keepalived \
    curl \
    tcpdump \
 && apt-get clean && rm -rf /var/lib/apt/lists/*


# Création du dossier de l'application
WORKDIR /app

# Copie des fichiers dans le conteneur
COPY main.py /app/
COPY firewall.sh /app/
COPY keepalived.conf /etc/keepalived/keepalived.conf

# Rendre les scripts exécutables
RUN chmod +x /app/firewall.sh

# Installation des dépendances Python
RUN pip install flask prometheus_client requests

# Exposition des ports pour Flask et Prometheus
EXPOSE 7049 9149

# Démarrage du conteneur
CMD ["/app/firewall.sh"]

