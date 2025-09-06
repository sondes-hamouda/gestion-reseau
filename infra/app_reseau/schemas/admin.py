from pydantic import BaseModel, EmailStr

class AdminBase(BaseModel):
    username: str
    email: EmailStr

class AdminCreate(AdminBase):
    password: str

class AdminUpdate(BaseModel):
    username: str | None = None
    email: EmailStr | None = None
    password: str | None = None

class AdminOut(AdminBase):
    id: int

    class Config:  # ✅ Indentation corrigée ici (4 espaces)
        from_attributes = True  # ✅ pour Pydantic v2

