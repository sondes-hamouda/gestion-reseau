FROM python:3.11-slim

# Installer gcc et iproute2 (pour la commande ip)
RUN apt-get update && apt-get install -y --no-install-recommends gcc iproute2 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

# Mettre à jour pip, setuptools, wheel
RUN pip install --upgrade pip setuptools wheel

# Installer une version compatible de sqlalchemy avant le reste
RUN pip install sqlalchemy==1.4.46

# Installer les autres dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

COPY start.sh /start.sh
RUN chmod +x /start.sh

EXPOSE 5055

CMD ["/start.sh"]

