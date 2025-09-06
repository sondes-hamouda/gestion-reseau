import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime
from flask import Blueprint, jsonify, request
from prometheus_client import Gauge
from elasticsearch import Elasticsearch
import psycopg2
from psycopg2.extras import RealDictCursor
import uuid

# Blueprint sans url_prefix ici
produit_ia_bp = Blueprint('produit_ia', __name__)

# Connexion Elasticsearch
es = Elasticsearch(hosts=["http://elasticsearch:9200"])

# Prometheus
stock_prediction_gauge = Gauge('stock_prediction_value', 'Prévision du stock pour chaque produit', ['produit_id'])

def get_db_connection():
    return psycopg2.connect(
        host="postgres",
        database="pfe_db",
        user="postgres",
        password="postgres"
    )

def get_produit_id_par_nom(nom):
    conn = get_db_connection()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute('SELECT id FROM stock WHERE nom = %s', (nom,))
        produit = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    return produit['id'] if produit else None

def ajouter_point_historique(produit_id, quantite):
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO historique_stock (produit_id, timestamp, quantite)
            VALUES (%s, %s, %s)
        """, (produit_id, datetime.now(), quantite))
        conn.commit()
    finally:
        cur.close()
        conn.close()

def charger_historique(produit_id):
    conn = get_db_connection()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("""
            SELECT timestamp, quantite
            FROM historique_stock
            WHERE produit_id = %s
            ORDER BY timestamp ASC
        """, (produit_id,))
        data = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return data

def predire_stock(produit_id, jours=7):
    data = charger_historique(produit_id)
    if len(data) < 2:
        return None

    t0 = data[0]['timestamp']
    X = np.array([(d['timestamp'] - t0).days for d in data]).reshape(-1, 1)
    y = np.array([d['quantite'] for d in data])

    model = LinearRegression()
    model.fit(X, y)

    futur = np.array([[X[-1][0] + jours]])
    prediction = model.predict(futur)[0]

    return max(0, round(prediction))

# Routes API

@produit_ia_bp.route('/', methods=['GET'])
def api_liste_produits():
    conn = get_db_connection()
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("SELECT id, nom, description, quantite, seuil_alerte FROM stock")
        produits = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return jsonify(produits)

@produit_ia_bp.route('/<nom>/prediction', methods=['GET'])
def prediction_stock_par_nom(nom):
    produit_id = get_produit_id_par_nom(nom)
    if not produit_id:
        return jsonify({"message": "Produit introuvable"}), 404

    prediction = predire_stock(produit_id)
    if prediction is None:
        return jsonify({"message": "Pas assez de données pour prédire."}), 400

    stock_prediction_gauge.labels(produit_id=produit_id).set(prediction)

    es.index(index="journal_ia", document={
        "action": "prediction_stock",
        "produit_id": produit_id,
        "nom_produit": nom,
        "prediction": prediction,
        "timestamp": datetime.now().isoformat()
    })

    return jsonify({
        "produit_id": produit_id,
        "nom_produit": nom,
        "quantite_predite_dans_7_jours": prediction
    }), 200

@produit_ia_bp.route('/', methods=['POST'])
def creer_produit():
    data = request.get_json() or {}

    nom = data.get('nom')
    description = data.get('description', '')

    try:
        quantite = int(data.get('quantite', 0))
        if quantite < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"message": "La quantité doit être un entier positif."}), 400

    try:
        seuil_alerte = int(data.get('seuil_alerte', 10))
        if seuil_alerte < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"message": "Le seuil d'alerte doit être un entier positif."}), 400

    if not nom or not isinstance(nom, str) or not nom.strip():
        return jsonify({"message": "Le nom du produit est obligatoire."}), 400

    conn = get_db_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO stock (nom, description, quantite, seuil_alerte, cree_le)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """, (
            nom.strip(),
            description.strip(),
            quantite,
            seuil_alerte,
            datetime.now()
        ))
        produit_id = cur.fetchone()[0]
        conn.commit()
    finally:
        cur.close()
        conn.close()

    es.index(index="journal_ia", document={
        "action": "creation_produit",
        "produit_id": produit_id,
        "nom_produit": nom,
        "quantite": quantite,
        "seuil_alerte": seuil_alerte,
        "timestamp": datetime.now().isoformat()
    })

    return jsonify({"message": f"Produit '{nom}' ajouté avec succès.", "produit_id": produit_id}), 201


@produit_ia_bp.route('/<produit_id>', methods=['DELETE'])
def supprimer_produit(produit_id):
    conn = get_db_connection()
    try:
        cur = conn.cursor()

        # Vérifie si le produit existe
        cur.execute("SELECT 1 FROM stock WHERE id = %s", (produit_id,))
        if not cur.fetchone():
            return jsonify({"message": "Produit introuvable."}), 404

        # Supprime le produit
        cur.execute("DELETE FROM stock WHERE id = %s", (produit_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    es.index(index="journal_ia", document={
        "action": "suppression_produit",
        "produit_id": produit_id,
        "timestamp": datetime.now().isoformat()
    })

    return jsonify({"message": "Produit supprimé avec succès."}), 200

