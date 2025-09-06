from pydantic import BaseModel, EmailStr
from typing import Optional

# Schéma de base utilisé en héritage
class UserBase(BaseModel):
    email: EmailStr
    prenom: str
    nom: str

# Pour l'inscription d'un utilisateur
class UserCreate(UserBase):
    password: str

# Pour afficher un utilisateur (ex: dans un GET)
class UserOut(UserBase):
    id: int
    is_active: bool

    class Config:
        orm_mode = True

# Pour l’authentification (login)
class UserLogin(BaseModel):
    email: EmailStr
    password: str

