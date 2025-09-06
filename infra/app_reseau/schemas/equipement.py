from pydantic import BaseModel

class EquipementBase(BaseModel):
    nom: str
    type: str
    ip: str
    emplacement: str | None = None
    statut: str  # changer bool -> str pour recevoir "Actif"/"Inactif"
    container_name: str | None = None

class EquipementCreate(EquipementBase):
    pass

class EquipementOut(EquipementBase):
    id: str  # Docker container ID

    class Config:
        from_attributes = True  # Pydantic v2

