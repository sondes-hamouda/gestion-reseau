from flask import Flask, render_template, abort
from gestion_stock import stock_bp
from gestion_livraison import livraison_bp
from gestion_produit import produit_ia_bp
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')

# Enregistrement des Blueprints API avec URL prefix unique ici
app.register_blueprint(stock_bp, url_prefix="/api/stock")
app.register_blueprint(livraison_bp, url_prefix="/api/livraison")
app.register_blueprint(produit_ia_bp, url_prefix="/api/produits")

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
        # Log l'erreur si besoin
        print(f"Erreur de connexion à la base de données : {e}")
        return None

@app.route('/livraison/modifier/<int:id>')  # <int:id> assure que id est un entier
def livraison_modifier(id):
    conn = get_db_connection()
    if not conn:
        return "Erreur de connexion à la base de données", 500

    with conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM livraisons WHERE id = %s", (id,))
            livraison = cur.fetchone()

    conn.close()

    if not livraison:
        # On peut utiliser abort pour renvoyer une 404 avec page personnalisée si tu en crées une
        abort(404, description="Livraison introuvable")

    return render_template("livraison/modifier.html", livraison=livraison)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html', message=e.description), 404

@app.route('/')
def index():
    return render_template('index.html')

# Pages HTML - Stock
@app.route('/stock/liste')
def stock_liste():
    return render_template('stock/liste.html')

@app.route('/stock/ajouter')
def stock_ajouter():
    return render_template('stock/ajouter.html')

@app.route('/stock/modifier/<int:id>')
def stock_modifier(id):
    # Ici tu peux aussi récupérer les données à afficher pour modification si besoin
    return render_template('stock/modifier.html')

@app.route('/stock/alerts')
def stock_alerts():
    return render_template('stock/alerts.html')

# Pages HTML - Livraison
@app.route('/livraison/liste')
def livraison_liste():
    return render_template('livraison/liste.html')

@app.route('/livraison/ajouter')
def livraison_ajouter():
    return render_template('livraison/ajouter.html')

@app.route('/livraison/historique')
def livraison_historique():
    return render_template('livraison/historique.html')

# Pages HTML - Produit
@app.route('/produit/liste')
def produit_liste():
    return render_template('produit/liste.html')

@app.route('/produit/ajouter')
def produit_ajouter():
    return render_template('produit/ajouter.html')

@app.route('/produit/prediction')
def produit_prediction():
    return render_template('produit/prediction.html')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5050, debug=True)

