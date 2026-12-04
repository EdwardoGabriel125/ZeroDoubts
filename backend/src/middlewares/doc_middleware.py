from uuid import UUID

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from config.database import get_db
from middlewares.auth_middleware import get_current_user
from models.doc_model import document_owner, get_document, get_doc_permission, get_user_relation_with_document
from models.chat_model import get_conversation_for_user
from models_view.auth_model_view import User

def id_owner_document_check(doc_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = document_owner(doc_id=doc_id,user_id=current_user.id, db=db)

    if not doc:
        raise HTTPException(
            status_code=403,
            detail="Proibido, você não é o dono deste documento."
        )
    return doc

def check_view_conditions(doc_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    does_doc_exists = get_document(doc_id=doc_id, db=db)

    if not does_doc_exists:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    
    doc_permission = get_doc_permission(doc_id=doc_id, db=db)

    if not doc_permission:
        raise HTTPException(status_code=500, detail="Documento sem permissão configurada.")

    if doc_permission.owner_id == current_user.id:
        return

    user_doc_relation = get_user_relation_with_document(doc_id=doc_id, user_id=current_user.id, db=db)

    if not user_doc_relation:
        raise HTTPException(status_code=403, detail="Você não tem permissão para acessar esse documento.")

def check_view_conditions_by_chat_id(chat_id: UUID, current_user: User = Depends(get_current_user),db: Session = Depends(get_db)):
    chat = get_conversation_for_user(conversation_id=chat_id, user_id=current_user.id, db=db)

    if not chat:
        raise HTTPException(status_code=404, detail="Chat não encontrado.")

def owner_or_relation_document_check(doc_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = get_document(doc_id=doc_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado")

    doc_permission = get_doc_permission(doc_id=doc_id, db=db)

    if not doc_permission:
        raise HTTPException(status_code=500, detail="Documento sem permissão configurada.")

    if doc_permission.owner_id == current_user.id:
        return {"doc": doc, "is_owner": True, "access_type": "owner"}

    user_doc_relation = get_user_relation_with_document(doc_id=doc_id, user_id=current_user.id, db=db)

    if not user_doc_relation:
        raise HTTPException(status_code=403, detail="Você não tem permissão para acessar esse documento.")

    return {"doc": doc, "is_owner": False, "access_type": user_doc_relation.relation_type}

def resolve_panel_access(doc_id: UUID, current_user: User, db: Session):
    doc = get_document(doc_id=doc_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    doc_permission = get_doc_permission(doc_id=doc_id, db=db)

    if not doc_permission:
        raise HTTPException(status_code=500, detail="Documento sem permissão configurada.")

    if doc_permission.owner_id == current_user.id:
        return {"doc": doc, "is_owner": True, "access_type": "owner"}

    user_doc_relation = get_user_relation_with_document(doc_id=doc_id, user_id=current_user.id, db=db)

    if user_doc_relation and user_doc_relation.relation_type == "gerente":
        return {"doc": doc, "is_owner": False, "access_type": "gerente"}

    raise HTTPException(status_code=403, detail="Somente o dono ou um gerente do documento pode acessar o painel.")


def panel_access_check(doc_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return resolve_panel_access(doc_id=doc_id, current_user=current_user, db=db)


def panel_owner_check(doc_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    access = resolve_panel_access(doc_id=doc_id, current_user=current_user, db=db)

    if not access["is_owner"]:
        raise HTTPException(status_code=403, detail="Somente o dono do documento pode modificar o painel.")

    return access
