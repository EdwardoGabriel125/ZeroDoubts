from models_view.chat_model_view import Conversation, Message


def message_DTO(message: Message) -> dict:
    return {
        "id": message.id,
        "role": message.role,
        "content": message.content,
        "page_from_doc": message.page_from_doc,
        "answered": message.answered,
        "created_at": message.created_at,
    }


def conversation_DTO(conversation: Conversation, messages: list[Message]) -> dict:
    return {
        "chat_id": conversation.id,
        "document_id": conversation.document_id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "messages": [message_DTO(message) for message in messages],
    }
