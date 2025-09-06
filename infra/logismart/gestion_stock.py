from flask import Blueprint, request, jsonify
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from elasticsearch import Elasticsearch
from prometheus_client import Counter

import uuid

# Blueprint Flask
stock_bp = Blueprint('stock', __name__)

# Connexion PostgreSQL
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host="postgres",
            database="pfe_db",
            user="postgres",
            password="postgres"
        )
        return conn
    except psycopg2.Error as e:
        print(f"Erreur de connexion DB: {e}")
        return None

# Connexion Elasticsearch
es = Elasticsearch(hosts=["http://elasticsearch:9200"])

# Compteur Prometheus
stock_alert_counter = Counter(
    'stock_alerts_total',
    'Nombre total d’alertes de stock critique'
)

# Logger vers Elasticsearch
def log_elasticsearch(action, details):
    try:
        es.index(index="journal_stock", document={
            "action": action,
            **details,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        print(f"Erreur Elasticsearch: {e}")

# Validation des données
def valider_produit(data, creation=False):
    if creation:
        if not data.get("nom"):
            return False, "Le champ 'nom' est obligatoire."
        if not isinstance(data.get("quantite", 0), int) or data["quantite"] < 0:
            return False, "La quantité doit être un entier positif ou nul."
        if not isinstance(data.get("seuil_alerte", 10), int) or data["seuil_alerte"] < 0:
            return False, "Le seuil d'alerte doit être un entier positif ou nul."
    else:
        if "quantite" in data and (not isinstance(data["quantite"], int) or data["quantite"] < 0):
            return False, "La quantité doit être un entier positif ou nul."
        if "seuil_alerte" in data and (not isinstance(data["seuil_alerte"], int) or data["seuil_alerte"] < 0):
            return False, "Le seuil d'alerte doit être un entier positif ou nul."
    return True, ""

# 📥 POST : Ajouter un produit
@stock_bp.route('', methods=['POST'])
def ajouter_produit():
    data = request.get_json()
    if not data:
        return jsonify({"message": "Données JSON invalides ou manquantes."}), 400

    valide, message = valider_produit(data, creation=True)
    if not valide:
        return jsonify({"message": message}), 400

    quantite = data.get("quantite", 0)
    seuil_alerte = data.get("seuil_alerte", 10)
    nom = data["nom"].strip()

    conn = get_db_connection()
    if not conn:
        return jsonify({"message": "Erreur de connexion à la base de données."}), 500

    try:
        with conn:
            with conn.cursor() as cur:
                # Vérifier unicité nom produit
                cur.execute("SELECT id FROM stock WHERE nom = %s", (nom,))
                if cur.fetchone():
                    return jsonify({"message": "Un produit avec ce nom existe déjà."}), 400

                cur.execute("""
                    INSERT INTO stock (nom, description, quantite, seuil_alerte, cree_le)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    nom,
                    data.get("description", "").strip(),
                    quantite,
                    seuil_alerte,
                    datetime.now()
                ))
                produit_id = cur.fetchone()[0]

        log_elasticsearch("ajout", {"id_produit": produit_id, "nom": nom})

        if quantite < seuil_alerte:
            stock_alert_counter.inc()
            log_elasticsearch("alerte_stock", {
                "id_produit": produit_id,
                "nom": nom,
                "quantite": quantite,
                "seuil": seuil_alerte,
                "type": "stock_critique"
            })

        return jsonify({"id": produit_id, "message": "Produit ajouté avec succès."}), 201
    except Exception as e:
        print(f"Erreur serveur: {e}")
        return jsonify({"message": f"Erreur serveur: {e}"}), 500
    finally:
        conn.close()



# 📤 GET : Tous les produits
@stock_bp.route('', methods=['GET'])
def get_produits():
    conn = get_db_connection()
    if not conn:
        return jsonify({"message": "Erreur de connexion à la base de données."}), 500

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute('SELECT * FROM stock ORDER BY nom ASC')
            produits = cur.fetchall()
        return jsonify(produits), 200
    except Exception as e:
        print(f"Erreur serveur: {e}")
        return jsonify({"message": f"Erreur serveur: {e}"}), 500
    finally:
        conn.close()

# 🔍 GET : Produit par ID
@stock_bp.route('/<id>', methods=['GET'])
def get_produit(id):
    conn = get_db_connection()
    if not conn:
        return jsonify({"message": "Erreur de connexion à la base de données."}), 500

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute('SELECT * FROM stock WHERE id = %s', (id,))
            produit = cur.fetchone()
        if produit is None:
            return jsonify({'message': 'Produit non trouvé'}), 404
        return jsonify(produit), 200
    except Exception as e:
        print(f"Erreur serveur: {e}")
        return jsonify({"message": f"Erreur serveur: {e}"}), 500
    finally:
        conn.close()

# ✏️ PUT : Modifier un produit
@stock_bp.route('/<id>', methods=['PUT'])
def modifier_produit(id):
    data = request.get_json()
    if not data:
        return jsonify({"message": "Données JSON invalides ou manquantes."}), 400

    valide, message = valider_produit(data)
    if not valide:
        return jsonify({"message": message}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"message": "Erreur de connexion à la base de données."}), 500

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE stock SET quantite = %s, seuil_alerte = %s WHERE id = %s
                """, (
                    data.get("quantite"),
                    data.get("seuil_alerte"),
                    id
                ))
                if cur.rowcount == 0:
                    return jsonify({"message": "Produit non trouvé"}), 404
        log_elasticsearch("modification", {"id_produit": id})
        return jsonify({"message": "Produit mis à jour"}), 200
    except Exception as e:
        print(f"Erreur serveur: {e}")
        return jsonify({"message": f"Erreur serveur: {e}"}), 500
    finally:
        conn.close()

# 🗑 DELETE : Supprimer un produit
@stock_bp.route('/<id>', methods=['DELETE'])
def supprimer_produit(id):
    conn = get_db_connection()
    if not conn:
        return jsonify({"message": "Erreur de connexion à la base de données."}), 500

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute('DELETE FROM stock WHERE id = %s', (id,))
                if cur.rowcount == 0:
                    return jsonify({"message": "Produit non trouvé"}), 404
        log_elasticsearch("suppression", {"id_produit": id})
        return jsonify({"message": "Produit supprimé"}), 200
    except Exception as e:
        print(f"Erreur serveur: {e}")
        return jsonify({"message": f"Erreur serveur: {e}"}), 500
    finally:
        conn.close()

# 🚨 GET : Produits en stock critique
@stock_bp.route('/alerts', methods=['GET'])
def produits_en_alerte():
    conn = get_db_connection()
    if not conn:
        return jsonify({"message": "Erreur de connexion à la base de données."}), 500

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute('SELECT * FROM stock WHERE quantite < seuil_alerte ORDER BY nom ASC')
            alertes = cur.fetchall()
        return jsonify(alertes), 200
    except Exception as e:
        print(f"Erreur serveur: {e}")
        return jsonify({"message": f"Erreur serveur: {e}"}), 500
    finally:
        conn.close()

