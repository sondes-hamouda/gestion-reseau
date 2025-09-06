from pydantic import BaseModel, EmailStr
class Token(BaseModel):
    access_token: str
    token_type: str

class UserBase(BaseModel):
    nom: str
    prenom: str
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(UserBase):
    id: int
    is_active: bool

    class Config:
        orm_mode = True
