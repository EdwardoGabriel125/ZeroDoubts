from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.database import get_db
from middlewares.doc_middleware import check_view_conditions, check_view_conditions_by_chat_id
from middlewares.auth_middleware import get_current_user

from models_view.auth_model_view import User
from schemas.chat_schema import Chat_Content

from services.chat_service import chat_embending, chats_for_user, chat_for_user

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.get("/all")
def chats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chats_from_user = chats_for_user(user_id=user.id, db=db)

    return {"message" : "Todos os chats pegos", "chats" : chats_from_user}


@router.post("/{doc_id}", dependencies=[Depends(check_view_conditions)])
def ask_ai_new_chat(doc_id: UUID, chat_user: Chat_Content, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chat_response = chat_embending(
        doc_id=doc_id,
        chat_id=None,
        user_id=user.id,
        user_message=chat_user.user_content,
        db=db,
    )

    return chat_response


@router.post("/{doc_id}/{chat_id}", dependencies=[Depends(check_view_conditions)])
def ask_ai(doc_id: UUID, chat_id: UUID, chat_user: Chat_Content, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chat_response = chat_embending(
        doc_id=doc_id,
        chat_id=chat_id,
        user_id=user.id,
        user_message=chat_user.user_content,
        db=db,
    )

    return chat_response

@router.get("/{chat_id}", dependencies=[Depends(check_view_conditions_by_chat_id)])
def get_chat(chat_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    chat = chat_for_user(chat_id=chat_id, user_id=user.id, db=db)

    return {"message" : "Chat pego", "chat" : chat}