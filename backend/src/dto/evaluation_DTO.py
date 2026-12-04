from models_view.panel_model_view import DocumentEvaluation


def _evaluation_context(evaluation: DocumentEvaluation) -> dict:
    message = evaluation.message
    question = None

    if message and message.conversation:
        # As mensagens já vêm ordenadas por created_at. A pergunta avaliada é a
        # última mensagem do usuário antes da resposta da IA.
        for candidate in message.conversation.messages:
            if candidate.id == message.id:
                break

            if candidate.role == "user":
                question = candidate.content

    return {
        "user_name": evaluation.user.name if evaluation.user else None,
        "question": question,
        "answer": message.content if message else None,
    }


def evaluation_owner_DTO(evaluation: DocumentEvaluation) -> dict:
    return {
        "id": evaluation.id,
        "conversation_id": evaluation.conversation_id,
        "message_id": evaluation.message_id,
        "user_id": evaluation.user_id,
        "rating": evaluation.rating,
        "comment": evaluation.comment,
        "found_answer": evaluation.found_answer,
        "created_at": evaluation.created_at,
        **_evaluation_context(evaluation),
    }


def evaluation_manager_DTO(evaluation: DocumentEvaluation) -> dict:
    return {
        "id": evaluation.id,
        "rating": evaluation.rating,
        "comment": evaluation.comment,
        "found_answer": evaluation.found_answer,
        "created_at": evaluation.created_at,
        **_evaluation_context(evaluation),
    }
