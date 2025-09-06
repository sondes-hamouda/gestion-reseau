from flask import Blueprint, request, jsonify
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from elasticsearch import Elasticsearch

livraison_bp = Blueprint('livraison', __name__)

# Connexion PostgreSQL
def get_db_connection():
    return psycopg2.connect(
        host="postgres",
        database="pfe_db",
        user="postgres",
        password="postgres"
    )

# Connexion Elasticsearch
es = Elasticsearch(hosts=["http://elasticsearch:9200"])

def log_elasticsearch(action, payload):
    try:
        es.index(index="journal_livraisons", document={
            "action": action,
            "timestamp": datetime.now().isoformat(),
            **payload
        })
    except Exception as e:
        print(f"[Elasticsearch] Erreur lors du log : {e}")

# GET - Toutes les livraisons
@livraison_bp.route('', methods=['GET'])
def get_livraisons():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT * FROM livraisons')
    livraisons = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(livraisons), 200

# POST - Créer une livraison
@livraison_bp.route('', methods=['POST'])
def creer_livraison():
    data = request.get_json()
    if not data:
        return jsonify({'message': 'Aucune donnée reçue'}), 400

    try:
        produit_id = int(data.get('produit_id'))  # produit_id est un entier
        nom_produit = data.get('nom_produit')
        destinataire = data.get('destinataire', 'inconnu')
        quantite = int(data.get('quantite', 0))
        statut = data.get('statut', 'en cours')
    except (TypeError, ValueError):
        return jsonify({'message': 'Types de données invalides'}), 400

    if not produit_id or not nom_produit or quantite <= 0:
        return jsonify({'message': 'Champs requis manquants ou quantite invalide'}), 400

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Vérification du produit (id_int integer)
    cur.execute('SELECT * FROM stock WHERE id_int = %s', (produit_id,))
    produit = cur.fetchone()
    if not produit:
        cur.close()
        conn.close()
        return jsonify({'message': 'Produit introuvable'}), 404

    if produit['quantite'] < quantite:
        cur.close()
        conn.close()
        return jsonify({'message': 'Stock insuffisant'}), 400

    # Mise à jour du stock
    cur.execute('UPDATE stock SET quantite = quantite - %s WHERE id_int = %s', (quantite, produit_id))

    # Création de la livraison (id auto-incrémenté)
    cur.execute("""
        INSERT INTO livraisons (produit_id, nom_produit, quantite, destinataire, statut, cree_le)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
    """, (produit_id, nom_produit, quantite, destinataire, statut, datetime.now()))
    livraison_id = cur.fetchone()['id']

    conn.commit()
    cur.close()
    conn.close()

    log_elasticsearch("creation_livraison", {
        "id_livraison": livraison_id,
        "produit_id": produit_id,
        "nom_produit": nom_produit,
        "quantite": quantite,
        "destinataire": destinataire,
        "statut": statut
    })

    return jsonify({
        'id': livraison_id,
        'nom_produit': nom_produit,
        'quantite': quantite,
        'destinataire': destinataire,
        'statut': statut
    }), 201

# GET - Livraisons par statut
@livraison_bp.route('/statut/<statut>', methods=['GET'])
def get_livraisons_par_statut(statut):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT * FROM livraisons WHERE statut = %s', (statut,))
    livraisons = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(livraisons), 200

# GET - Livraison par ID (id est int)
@livraison_bp.route('/<int:id>', methods=['GET'])
def get_livraison(id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT * FROM livraisons WHERE id = %s', (id,))
    livraison = cur.fetchone()
    cur.close()
    conn.close()
    if livraison:
        return jsonify(livraison), 200
    return jsonify({'message': 'Livraison introuvable'}), 404

# PUT - Modifier une livraison (id est int)
@livraison_bp.route('/<int:id>', methods=['PUT'])
def modifier_livraison(id):
    data = request.get_json()
    if not data:
        return jsonify({"message": "Aucune donnée reçue"}), 400

    champs_update = ', '.join([f"{k} = %s" for k in data.keys()])
    valeurs = list(data.values())

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f"UPDATE livraisons SET {champs_update} WHERE id = %s", (*valeurs, id))

    if cur.rowcount == 0:
        cur.close()
        conn.close()
        return jsonify({'message': 'Livraison introuvable'}), 404

    conn.commit()
    cur.close()
    conn.close()

    log_elasticsearch("modification_livraison", {
        "id_livraison": id,
        "modifications": data
    })

    return jsonify({'message': 'Livraison mise à jour'}), 200

# POST - Marquer comme livrée (id int)
@livraison_bp.route('/<int:id>/livree', methods=['POST'])
def marquer_livraison_livree(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        'UPDATE livraisons SET statut = %s, livree_le = %s WHERE id = %s',
        ('livrée', datetime.now(), id)
    )
    conn.commit()
    cur.close()
    conn.close()

    log_elasticsearch("livraison_livree", {"id_livraison": id})
    return jsonify({'message': 'Livraison marquée comme livrée'}), 200

# DELETE - Supprimer une livraison (id int)
@livraison_bp.route('/<int:id>', methods=['DELETE'])
def supprimer_livraison(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM livraisons WHERE id = %s', (id,))
    conn.commit()
    cur.close()
    conn.close()

    log_elasticsearch("suppression_livraison", {"id_livraison": id})
    return jsonify({'message': 'Livraison supprimée'}), 200

# GET - Toutes les livraisons (doublon mais dédié API)
@livraison_bp.route('/all', methods=['GET'])
def get_all_livraisons():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT * FROM livraisons')
    livraisons = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify(livraisons), 200

