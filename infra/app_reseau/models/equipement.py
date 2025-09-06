# utils/equipements.py

from typing import List, Optional
from dataclasses import dataclass, field

@dataclass
class Equipement:
    id: int
    nom: str
    ip: str
    type: str
    statut: bool
    container_name: str

# Simuler une base de données en mémoire
_equipements_db: List[Equipement] = []

def get_all_equipements() -> List[Equipement]:
    """Retourne la liste de tous les équipements."""
    return _equipements_db

def get_equipement_by_id(equipement_id: int) -> Optional[Equipement]:
    """Retourne un équipement par son ID ou None si non trouvé."""
    for eq in _equipements_db:
        if eq.id == equipement_id:
            return eq
    return None

def create_equipement(nom: str, ip: str, type_: str, statut: bool, container_name: str) -> Equipement:
    """Crée un nouvel équipement avec un ID auto-incrémenté."""
    new_id = max([eq.id for eq in _equipements_db], default=0) + 1
    nouvel_equipement = Equipement(id=new_id, nom=nom, ip=ip, type=type_, statut=statut, container_name=container_name)
    _equipements_db.append(nouvel_equipement)
    return nouvel_equipement

def update_equipement(equipement_id: int, nom: Optional[str] = None, ip: Optional[str] = None,
                      type_: Optional[str] = None, statut: Optional[bool] = None,
                      container_name: Optional[str] = None) -> bool:
    """Met à jour les informations d’un équipement. Retourne True si succès, False sinon."""
    eq = get_equipement_by_id(equipement_id)
    if eq is None:
        return False
    if nom is not None:
        eq.nom = nom
    if ip is not None:
        eq.ip = ip
    if type_ is not None:
        eq.type = type_
    if statut is not None:
        eq.statut = statut
    if container_name is not None:
        eq.container_name = container_name
    return True

def delete_equipement(equipement_id: int) -> bool:
    """Supprime un équipement par son ID. Retourne True si supprimé, False sinon."""
    global _equipements_db
    initial_len = len(_equipements_db)
    _equipements_db = [eq for eq in _equipements_db if eq.id != equipement_id]
    return len(_equipements_db) < initial_len

def activer_equipement(equipement_id: int) -> bool:
    """Active un équipement."""
    return update_equipement(equipement_id, statut=True)

def desactiver_equipement(equipement_id: int) -> bool:
    """Désactive un équipement."""
    return update_equipement(equipement_id, statut=False)
