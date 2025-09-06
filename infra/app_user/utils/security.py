from fastapi import Request
from sqlalchemy.orm import Session
from models.user import User
from jose import jwt

SECRET_KEY = "TON_SECRET_KEY"  # ⚠️ Remplace par ta clé secrète
ALGORITHM = "HS256"


async def get_current_user_from_cookie(request: Request, db: Session) -> User | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        token = token.replace("Bearer ", "")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            return None
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception:
        return None

