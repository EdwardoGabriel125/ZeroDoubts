from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.database import get_db
from dto.user_DTO import user_DTO
from middlewares.auth_middleware import can_user_modify_id
from schemas.auth_schema import Login, Register, Update
from services.auth_service import register as register_service, login as login_service, delete as delete_service, update as update_service

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login")
def login(user: Login, db: Session = Depends(get_db)):
    user_db, jwt = login_service(user=user, db=db)
    return {"message": "usuário loggado com sucesso", "user": user_DTO(user_db), "token": jwt}


@router.post("/register")
def register(user: Register, db: Session = Depends(get_db)):
    new_user = register_service(user=user, db=db)
    return {"message": "Usuário criado com sucesso", "user": user_DTO(new_user)}


@router.delete("/delete/{id}", dependencies=[Depends(can_user_modify_id)])
def delete(id: UUID, db: Session = Depends(get_db)):
    usuario_deletado = delete_service(id=id, db=db)
    return {"message": "Usuário deletado com sucesso", "usuario_deletado": user_DTO(usuario_deletado)}


@router.patch("/update/{id}", dependencies=[Depends(can_user_modify_id)])
def update(id: UUID, user: Update, db: Session = Depends(get_db)):
    updated_user = update_service(id=id, user=user, db=db)
    return {"message": "Usuário atualizado com sucesso", "user": user_DTO(updated_user)}
