from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from models_view.doc_model_view import Doc_chunk
from models_view.chat_model_view import Conversation, Message


def create_conversation(document_id: UUID, user_id: UUID, title: str | None, db: Session):
    conversation = Conversation(
        document_id=document_id,
        user_id=user_id,
        title=title,
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


def save_message(
    conversation_id: UUID,
    role: str,
    content: str,
    db: Session,
    page_from_doc: list[int] | None = None,
    answered: bool | None = None,
    commit: bool = True,
):
    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        page_from_doc=page_from_doc,
        answered=answered,
    )

    db.add(message)

    if commit:
        db.commit()
        db.refresh(message)
    else:
        db.flush()

    return message


def get_context(conversation_id: UUID, db: Session):
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    context = db.scalars(stmt).all()

    return context


def get_conversation_for_user(conversation_id: UUID, user_id: UUID, db: Session):
    stmt = (
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .where(Conversation.user_id == user_id)
    )
    conversation = db.scalars(stmt).first()

    return conversation


def get_conversation_for_user_and_document(conversation_id: UUID, document_id: UUID, user_id: UUID, db: Session):
    stmt = (
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .where(Conversation.document_id == document_id)
        .where(Conversation.user_id == user_id)
    )
    conversation = db.scalars(stmt).first()

    return conversation


def get_messages_by_conversation(conversation_id: UUID, db: Session):
    return get_context(conversation_id=conversation_id, db=db)


def get_all_conversations_for_user(user_id: UUID, db: Session):
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc())
    )
    conversations = db.scalars(stmt).all()

    return conversations


def get_similars(question_vector: list, doc_id: UUID, db: Session):
    stmt = (
        select(Doc_chunk)
        .where(Doc_chunk.document_id == doc_id)
        .order_by(Doc_chunk.embedding.cosine_distance(question_vector))
        .limit(5)
    )
    chunks = db.scalars(stmt).all()

    return chunks
