import logging
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from utils.ai_errors import AIError
from utils.answer_utils import is_not_found_answer
from utils.groq import normalize_question, chat_groq, get_ai_tone_prompt
from dto.chat_DTO import conversation_DTO
from models.chat_model import (
    create_conversation,
    get_context,
    get_conversation_for_user,
    get_conversation_for_user_and_document,
    get_messages_by_conversation,
    get_all_conversations_for_user,
    get_similars,
    save_message,
)
from models.doc_model import get_document
from models.panel_model import get_ai_config, get_glossary_for_prompt

from services.doc_service_task import get_embed_model

logger = logging.getLogger("zerodoubts.chat")


def chat_embending(doc_id: UUID, chat_id: UUID | None, user_id: UUID, user_message: str, db: Session):

    doc = get_document(doc_id=doc_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    if doc.status != "concluido":
        raise HTTPException(status_code=409, detail="Documento ainda não foi processado. Tente novamente em instantes.")

    conversation = None
    conversation_id = None

    if chat_id is not None:
        conversation = get_conversation_for_user_and_document(
            conversation_id=chat_id,
            document_id=doc_id,
            user_id=user_id,
            db=db,
        )

        if not conversation:
            raise HTTPException(status_code=404, detail="Chat não encontrado.")

        context_messages = get_context(conversation_id=chat_id, db=db)
        conversation_id = conversation.id
    else:
        context_messages = []

    try:
        text_to_encode = normalize_question(
            user_message=user_message,
            messages_context=context_messages,
            doc_title=doc.title,
            doc_description=doc.description,
            glossario=get_glossary_for_prompt(document_id=doc_id, db=db),
        )
    except AIError as exc:
        # A normalização é uma otimização de busca. Se ela falhar, a pergunta
        # original ainda serve para o retrieval e o chat não precisa quebrar.
        logger.warning(
            "Falha ao normalizar a pergunta; usando o texto original. code=%s motivo=%s",
            exc.code,
            exc.reason,
        )
        text_to_encode = {"normalized_question": user_message}

    vector = get_embed_model().encode(
        f"query: {text_to_encode['normalized_question']}",
        normalize_embeddings=True
    )

    question_vector = vector.tolist()

    context_chunks = get_similars(question_vector=question_vector, doc_id=doc_id, db=db)

    if not context_chunks:
        raise HTTPException(status_code=409, detail="O documento não possui conteúdo processado para responder.")

    chunks = [
        {
            "page": chunk.page_number,
            "context":chunk.chunk_text
        }

        for chunk in context_chunks
    ]

    ai_config = get_ai_config(document_id=doc_id, db=db)

    chat_dados = chat_groq(
        retrieved_context=chunks,
        user_message=user_message,
        doc_title=doc.title,
        doc_description=doc.description,
        messages_context=context_messages,
        tone_prompt=get_ai_tone_prompt(
            tone=ai_config.tone if ai_config else None,
            custom_tone_prompt=ai_config.custom_tone_prompt if ai_config else None,
        ),
        business_context=ai_config.business_context if ai_config else None,
        )

    # Só grava depois que a IA respondeu. Antes, uma falha deixava a mensagem
    # do usuário salva e cada nova tentativa criava uma duplicata no histórico.
    if conversation is None:
        conversation = create_conversation(
            document_id=doc_id,
            user_id=user_id,
            title=user_message[:80],
            db=db,
        )
        conversation_id = conversation.id

    answered = bool(chat_dados["encontrou_resposta"]) and not is_not_found_answer(
        chat_dados["ai_response"]
    )
    pages = chat_dados["page_from_doc"] if answered else []

    save_message(
        conversation_id=conversation_id,
        role="user",
        content=user_message,
        db=db,
        commit=False,
    )

    assistant_message = save_message(
        conversation_id=conversation_id,
        role="assistant",
        content=chat_dados["ai_response"],
        page_from_doc=pages,
        answered=answered,
        db=db,
    )

    return {
        "chat_id": conversation_id,
        "message_id": assistant_message.id,
        "pages": pages,
        "response": chat_dados["ai_response"],
        "answered": answered,
    }


def chat_for_user(chat_id: UUID, user_id: UUID, db: Session):
    conversation = get_conversation_for_user(conversation_id=chat_id, user_id=user_id, db=db)

    if not conversation:
        raise HTTPException(status_code=404, detail="Chat não encontrado.")

    messages = get_messages_by_conversation(conversation_id=chat_id, db=db)

    return conversation_DTO(conversation=conversation, messages=messages)


def chats_for_user(user_id: UUID, db: Session):
    conversations = get_all_conversations_for_user(user_id=user_id, db=db)

    if not conversations:
        return []

    return [
        conversation_DTO(conversation=conversation, messages=conversation.messages)
        for conversation in conversations
    ]
