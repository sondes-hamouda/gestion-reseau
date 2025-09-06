from sqlalchemy import Column, Integer, String, Boolean
from utils.db import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(128), nullable=False)
    prenom = Column(String(50), nullable=False)
    nom = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=False)  # Par défaut inactif, à valider par admin si besoin

