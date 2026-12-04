from uuid import UUID

import bcrypt
from fastapi import HTTPException
from sqlalchemy.orm import Session

from middlewares.auth_middleware import create_access_token
from models.auth_model import (
    get_user,
    get_user_by_email,
    register_user,
    delete_user as delete_user_db,
    update_user as update_user_db,
)
from schemas.auth_schema import Login, Register, Update


def register(user: Register, db: Session):
    user_exists = get_user_by_email(email=user.email, db=db)
    if user_exists:
        raise HTTPException(status_code=409, detail="Email já está registrado")

    salt = bcrypt.gensalt(rounds=12)
    password_hash = bcrypt.hashpw(user.password.encode('utf-8'), salt)

    user_db = register_user(user=user, password_hash=password_hash, db=db)
    return user_db


def login(user: Login, db: Session):
    user_db = get_user_by_email(email=user.email, db=db)
    if not user_db:
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")

    check_password = bcrypt.checkpw(user.password.encode('utf-8'), user_db.password.encode('utf-8'))
    if not check_password:
        raise HTTPException(status_code=401, detail="Email ou senha incorretos")

    jwt = create_access_token({"id": str(user_db.id), "email": user_db.email, "name": user_db.name})
    return user_db, jwt


def delete(id: UUID, db: Session):
    user_db = get_user(id=id, db=db)
    if not user_db:
        raise HTTPException(status_code=404, detail="Usuário não existe.")

    delete_user_db(user=user_db, db=db)
    return user_db


def update(id: UUID, user: Update, db: Session):
    user_db = get_user(id=id, db=db)
    if not user_db:
        raise HTTPException(status_code=404, detail="Usuário não existe.")

    if user.email and user.email != user_db.email:
        email_exists = get_user_by_email(email=user.email, db=db)
        if email_exists:
            raise HTTPException(status_code=409, detail="Email já está registrado")

    updated_user = update_user_db(id=id, user=user, db=db)
    return updated_user
