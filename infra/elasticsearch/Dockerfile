FROM docker.elastic.co/elasticsearch/elasticsearch:8.13.0

LABEL maintainer="hamoudasondes75@gmail.com"
LABEL description="Conteneur Elasticsearch pour la surveillance réseau"

# Définir les paramètres de configuration
COPY elasticsearch.yml /usr/share/elasticsearch/config/elasticsearch.yml

# Définir les variables d’environnement
ENV discovery.type=single-node
ENV ES_JAVA_OPTS="-Xms512m -Xmx512m"

EXPOSE 9200
