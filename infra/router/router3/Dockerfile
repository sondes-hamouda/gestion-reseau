# 📦 Base image avec Python et outils système essentiels
FROM python:3.11-slim

# 🛠️ Variables d’environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 📁 Répertoire de travail
WORKDIR /app

# 🧰 Installation des outils réseau et iptables
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    iproute2 \
    iptables \
    iputils-ping \
    curl \
    net-tools \
    procps \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

# 📄 Installation des dépendances Python
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# 📁 Copier le reste du code
COPY . /app

# ⚙️ Copier et rendre exécutable le script setup
COPY setup.sh /setup.sh
RUN chmod +x /setup.sh

# 📡 Exposer les ports utilisés (Flask, Prometheus, etc.)
EXPOSE 7039 9146

# 🚀 Lancer le script d’initialisation
CMD ["/setup.sh"]

