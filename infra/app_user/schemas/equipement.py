from pydantic import BaseModel, Field
from typing import Optional

class EquipementBase(BaseModel):
    nom: str = Field(..., min_length=1, description="Nom de l'équipement")
    type: str = Field(..., min_length=1, description="Type de l'équipement (ex: routeur, switch...)")
    ip: str = Field(..., pattern=r"^\d{1,3}(\.\d{1,3}){3}$", description="Adresse IP valide")

    emplacement: Optional[str] = Field(None, description="Emplacement physique ou logique")
    statut: bool = Field(..., description="Statut actif ou non")
    container_name: Optional[str] = Field(None, description="Nom du conteneur Docker associé, s'il y en a un")

class EquipementCreate(EquipementBase):
    """Données nécessaires pour créer un équipement"""
    pass

class EquipementOut(EquipementBase):
    id: int

    class Config:
        from_attributes = True  # Pydantic v2 pour lecture depuis ORM (SQLAlchemy par exemple)

