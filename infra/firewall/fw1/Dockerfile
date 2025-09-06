# Utilise une image Python allégée
FROM python:3.11-slim

# Installation des dépendances système utiles pour le firewall et le monitoring
RUN apt-get update && apt-get install -y --no-install-recommends \
    iputils-ping \
    iproute2 \
    iptables \
    keepalived \
    curl \
    tcpdump \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

# Création du répertoire de travail
WORKDIR /app

# Copie des fichiers de l'application
COPY main.py /app/
COPY firewall.sh /app/
COPY keepalived.conf /etc/keepalived/keepalived.conf

# Rendre les scripts exécutables
RUN chmod +x /app/firewall.sh

# Installation des dépendances Python
RUN pip install --no-cache-dir flask prometheus_client requests psutil

# Exposition des ports utilisés
EXPOSE 7050 9150

# Commande de démarrage
CMD ["/app/firewall.sh"]

