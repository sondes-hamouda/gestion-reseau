# utils/db.py

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# URL de connexion à la base PostgreSQL (nom du service Docker comme hôte)
SQLALCHEMY_DATABASE_URL = "postgresql://reseau_user:reseau_pass@app_reseau_db:5432/reseau_db"

# Création de l'engine SQLAlchemy
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True  # Pour éviter les erreurs de connexion morte
)

# Fabrique de sessions SQLAlchemy
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base ORM à utiliser pour les modèles
Base = declarative_base()

# Dépendance FastAPI : fournit une session de base de données à chaque requête
def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Fonction pour récupérer un utilisateur par email
def get_user_by_email(db: Session, email: str):
    from models.user import User  # Import ici pour éviter les imports circulaires
    return db.query(User).filter(User.email == email).first()

