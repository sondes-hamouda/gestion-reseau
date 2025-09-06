from sqlalchemy import Column, Integer, String, Boolean
from utils.db import Base

class Equipement(Base):
    __tablename__ = "equipements"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    ip = Column(String, nullable=False)
    type = Column(String, nullable=False)
    statut = Column(Boolean, default=True)  # True = actif
    container_name = Column(String, nullable=False)  # nom du conteneur Docker lié

