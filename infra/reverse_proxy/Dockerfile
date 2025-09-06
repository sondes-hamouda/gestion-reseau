# Utilise l'image officielle légère de NGINX
FROM nginx:alpine

# Copie de la configuration NGINX personnalisée
COPY default.conf /etc/nginx/conf.d/default.conf
COPY security_headers.conf /etc/nginx/conf.d/security_headers.conf

# Copie du script de démarrage
COPY start.sh /start.sh
RUN chmod +x /start.sh

# Exposition du port 80 (facultatif si déjà fait par défaut)
EXPOSE 80

# Commande de démarrage du conteneur
ENTRYPOINT ["/start.sh"]

