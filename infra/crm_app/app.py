from flask import Flask, render_template
import os
from flask_cors import CORS
from models import db
from routers_clients import clients_bp
from routers_commandes import commandes_bp

app = Flask(__name__)

# ✅ Ajoute une clé secrète
app.secret_key = os.environ.get("SECRET_KEY", "change_this_default_secret_key")

# Configuration PostgreSQL
app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"postgresql://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASS')}@"
    f"{os.environ.get('DB_HOST')}:5432/{os.environ.get('DB_NAME')}"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialisation
db.init_app(app)
CORS(app)

# Enregistrement des blueprints
app.register_blueprint(clients_bp)
app.register_blueprint(commandes_bp)

@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5055, debug=True)

