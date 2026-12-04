import os
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from config.database import get_db
from models.auth_model import get_user
from models_view.auth_model_view import User

SECRET_KEY = os.getenv("SECRET_KEY", "sua_chave_secreta_super_segura_aqui")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("id")
        email = payload.get("email")
        name = payload.get("name")
        if user_id is None or email is None or name is None:
            raise credentials_exception
        user_id = UUID(str(user_id))
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    user = get_user(id=user_id, db=db)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    return user


def can_user_modify_id(id: UUID, actual_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id_db = get_user(id=id, db=db)
    if not user_id_db:
        raise HTTPException(status_code=404, detail="Usuário a ser modificado não existe.")

    if actual_user.id != user_id_db.id:
        raise HTTPException(status_code=403, detail="Você não pode modificar esse usuário.")
