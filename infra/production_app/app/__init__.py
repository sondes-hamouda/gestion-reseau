from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.middleware.proxy_fix import ProxyFix
import os

# Initialisation des extensions
db = SQLAlchemy()
migrate = Migrate()

def create_app():
    app = Flask(__name__, static_url_path='/production/static')

    # ProxyFix pour gérer les headers du reverse proxy (Nginx)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    # Configuration base de données à partir des variables d'environnement
    db_user = os.getenv('DB_USER', 'user')
    db_password = os.getenv('DB_PASSWORD', 'password')
    db_host = os.getenv('DB_HOST', 'localhost')
    db_name = os.getenv('DB_NAME', 'production_db')

    app.config['SQLALCHEMY_DATABASE_URI'] = f'postgresql+psycopg2://{db_user}:{db_password}@{db_host}/{db_name}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev_secret_key')

    # Initialisation des extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Importer et enregistrer les Blueprints après création de l'app
    from app.routes.routes_machines import machines_bp
    from app.routes.routes_orders import orders_bp
    from app.routes.routes_index import index_bp

    # Routes HTML
    app.register_blueprint(index_bp)          # / et /orders HTML
    app.register_blueprint(machines_bp)       # /machines HTML

    # Routes API
    app.register_blueprint(orders_bp)         # /api/orders

    return app

