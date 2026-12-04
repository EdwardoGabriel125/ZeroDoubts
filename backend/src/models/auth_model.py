from uuid import UUID

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from models_view.auth_model_view import User
from schemas.auth_schema import Register, Update


def get_user_by_email(email: str, db: Session):
    stmt = select(User).where(User.email == email)
    user = db.scalars(stmt).first()
    return user


def get_user(id: UUID, db: Session):
    user = db.get(User, id)
    return user


def get_users_by_ids(ids: list[UUID], db: Session):
    if not ids:
        return []

    stmt = select(User).where(User.id.in_(ids))
    return db.scalars(stmt).all()


def register_user(user: Register, password_hash: bytes, db: Session):
    new_user = User(name=user.name, email=user.email, password=password_hash.decode('utf-8'))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def delete_user(user: User, db: Session):
    db.delete(user)
    db.commit()
    return user


def update_user(id: UUID, user: Update, db: Session):
    user_db = db.get(User, id)
    if not user_db:
        return None

    changes = user.model_dump(exclude_unset=True)

    if changes.get("name") is not None:
        user_db.name = changes["name"]

    if changes.get("email") is not None:
        user_db.email = changes["email"]

    if changes.get("password") is not None:
        salts = bcrypt.gensalt(rounds=12)
        password_hashed = bcrypt.hashpw(changes["password"].encode("utf-8"), salts)
        user_db.password = password_hashed.decode("utf-8")

    db.commit()
    db.refresh(user_db)
    return user_db
