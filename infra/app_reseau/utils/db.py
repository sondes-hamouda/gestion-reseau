from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# URL de connexion à la base PostgreSQL
SQLALCHEMY_DATABASE_URL = "postgresql://reseau_user:reseau_pass@app_reseau_db:5432/reseau_db"

# Création de l'engine SQLAlchemy avec option pool_pre_ping pour vérifier les connexions
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,  # Vérifie la connexion avant usage (utile pour éviter les erreurs de timeout)
)

# Fabrique de sessions SQLAlchemy (SessionLocal)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# Base declarative pour créer les modèles ORM
Base = declarative_base()

# Dépendance FastAPI pour obtenir une session DB à utiliser dans les routes
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

