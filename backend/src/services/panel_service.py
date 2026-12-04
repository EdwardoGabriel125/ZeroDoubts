from uuid import UUID

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dto.ai_config_DTO import ai_config_DTO
from dto.glossary_DTO import glossary_DTO
from config.limits import MAX_PDF_PAGES
from dto.panel_DTO import (
    frequent_question_DTO,
    frequent_question_detail_DTO,
    panel_manager_DTO,
    panel_metrics_DTO,
    panel_owner_DTO,
    processing_DTO,
)
from models.doc_model import (
    get_doc_permission,
    get_document,
    get_processing_job,
    get_user_relation_with_document,
)
from models.panel_model import (
    create_evaluation,
    create_glossary_term,
    get_ai_config,
    get_conversations_by_question,
    get_evaluation_by_message,
    get_evaluations,
    get_frequent_question,
    get_glossary_terms,
    get_message_for_evaluation,
    get_or_create_ai_config,
    refresh_frequent_questions,
    refresh_panel_metrics,
    update_ai_config,
    update_panel_rebuild_status,
)
from schemas.evaluation_schema import Evaluation_Content
from schemas.panel_schema import (
    AIConfig_Content,
    AIConfig_Update,
    Glossary_Content,
)
from services.doc_service_task import count_pdf_pages_from_path, process_document
from utils.groq import suggest_panel_improvements


def get_panel(doc_id: UUID, access: dict, db: Session):
    panel = refresh_panel_metrics(document_id=doc_id, db=db)
    frequent_questions = refresh_frequent_questions(document_id=doc_id, db=db)

    evaluations = get_evaluations(document_id=doc_id, db=db)
    glossary = get_glossary_terms(document_id=doc_id, db=db)
    processing = processing_DTO(get_processing_job(doc_id=doc_id, db=db))

    if access["is_owner"]:
        return panel_owner_DTO(
            doc=access["doc"],
            panel=panel,
            frequent_questions=frequent_questions,
            evaluations=evaluations,
            glossary=glossary,
            processing=processing,
        )

    return panel_manager_DTO(
        doc=access["doc"],
        panel=panel,
        frequent_questions=frequent_questions,
        evaluations=evaluations,
        glossary=glossary,
        processing=processing,
    )


def get_panel_question(doc_id: UUID, question_id: UUID, db: Session):
    question = get_frequent_question(document_id=doc_id, question_id=question_id, db=db)

    if not question:
        raise HTTPException(status_code=404, detail="Pergunta não encontrada neste documento.")

    conversations = get_conversations_by_question(
        document_id=doc_id,
        question=question.question,
        db=db,
    )

    return frequent_question_detail_DTO(question=question, conversations=conversations)


def add_glossary_term(doc_id: UUID, glossary: Glossary_Content, db: Session):
    try:
        term = create_glossary_term(
            document_id=doc_id,
            term=glossary.term,
            definition=glossary.definition,
            db=db,
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Esse termo já está no glossário deste documento.")

    return {
        "message": "Termo adicionado ao glossário.",
        "glossary": {
            "id": term.id,
            "term": term.term,
            "definition": term.definition,
            "created_at": term.created_at,
        },
    }


def list_glossary(doc_id: UUID, db: Session):
    terms = get_glossary_terms(document_id=doc_id, db=db)

    return [
        {
            "id": term.id,
            "term": term.term,
            "definition": term.definition,
            "created_at": term.created_at,
        }
        for term in terms
    ]


def get_ai_configuration(doc_id: UUID, access: dict, db: Session):
    ai_config = get_or_create_ai_config(document_id=doc_id, db=db)
    glossary = get_glossary_terms(document_id=doc_id, db=db)

    return {
        "access_type": access["access_type"],
        "config": ai_config_DTO(ai_config),
        "glossary": [glossary_DTO(term) for term in glossary],
    }


def save_ai_configuration(doc_id: UUID, ai_config_content: AIConfig_Content, db: Session):
    if ai_config_content.tone == "personalizado" and not ai_config_content.custom_tone_prompt:
        raise HTTPException(status_code=400, detail="Informe o prompt do tom personalizado.")

    ai_config = get_or_create_ai_config(document_id=doc_id, db=db)
    ai_config = update_ai_config(
        ai_config=ai_config,
        changes=ai_config_content.model_dump(),
        db=db,
    )

    return {
        "message": "Configuração da IA salva.",
        "config": ai_config_DTO(ai_config),
    }


def patch_ai_configuration(doc_id: UUID, ai_config_update: AIConfig_Update, db: Session):
    ai_config = get_ai_config(document_id=doc_id, db=db)

    if not ai_config:
        raise HTTPException(status_code=404, detail="Configuração da IA não encontrada para este documento.")

    changes = ai_config_update.model_dump(exclude_unset=True)
    resulting_tone = changes.get("tone", ai_config.tone)
    resulting_custom_prompt = changes.get("custom_tone_prompt", ai_config.custom_tone_prompt)

    if resulting_tone == "personalizado" and not resulting_custom_prompt:
        raise HTTPException(status_code=400, detail="Informe o prompt do tom personalizado.")

    ai_config = update_ai_config(ai_config=ai_config, changes=changes, db=db)

    return {
        "message": "Configuração da IA atualizada.",
        "config": ai_config_DTO(ai_config),
    }


def rebuild_rag(doc_id: UUID, apply_glossary: bool, background_tasks: BackgroundTasks, db: Session):
    doc = get_document(doc_id=doc_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    if not doc.file_path:
        raise HTTPException(status_code=409, detail="Documento sem arquivo original para reprocessar.")

    if doc.status == "processando":
        raise HTTPException(status_code=409, detail="Documento já está sendo processado.")

    try:
        page_count = count_pdf_pages_from_path(doc.file_path)
    except Exception:
        raise HTTPException(status_code=409, detail="Não foi possível ler o PDF original.")

    if page_count > MAX_PDF_PAGES:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Este PDF tem {page_count} páginas e excede o limite de "
                f"{MAX_PDF_PAGES} páginas. Envie uma versão menor para reprocessar."
            ),
        )

    doc.status = "processando"
    doc.error_message = None
    db.commit()

    update_panel_rebuild_status(document_id=doc_id, status="processando", db=db, is_rebuild=True)
    background_tasks.add_task(process_document, doc_id, doc.file_path, apply_glossary, True, True)

    return {
        "message": "Reprocessamento do RAG iniciado.",
        "status": "processando",
        "apply_glossary": apply_glossary,
    }


def generate_suggestions(doc_id: UUID, db: Session):
    panel = refresh_panel_metrics(document_id=doc_id, db=db)
    frequent_questions = refresh_frequent_questions(document_id=doc_id, db=db)
    evaluations = get_evaluations(document_id=doc_id, db=db)
    doc = get_document(doc_id=doc_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    evaluations_payload = [
        {
            "rating": evaluation.rating,
            "comment": evaluation.comment,
            "found_answer": evaluation.found_answer,
        }
        for evaluation in evaluations
    ]

    return suggest_panel_improvements(
        evaluations=evaluations_payload,
        frequent_questions=[frequent_question_DTO(question) for question in frequent_questions],
        metrics=panel_metrics_DTO(panel),
        doc_title=doc.title,
        doc_description=doc.description,
    )


def evaluate_message(message_id: UUID, user_id: UUID, evaluation: Evaluation_Content, db: Session):
    row = get_message_for_evaluation(message_id=message_id, db=db)

    if not row:
        raise HTTPException(status_code=404, detail="Mensagem não encontrada.")

    message, conversation = row

    if message.role != "assistant":
        raise HTTPException(status_code=400, detail="Somente respostas da IA podem ser avaliadas.")

    if conversation.user_id != user_id:
        raise HTTPException(status_code=403, detail="Você só pode avaliar respostas do seu próprio chat.")

    doc = get_document(doc_id=conversation.document_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    permission = get_doc_permission(doc_id=conversation.document_id, db=db)

    if not permission:
        raise HTTPException(status_code=500, detail="Documento sem permissão configurada.")

    if permission.owner_id == user_id:
        raise HTTPException(status_code=403, detail="O dono do documento não pode avaliar o próprio documento.")

    relation = get_user_relation_with_document(
        doc_id=conversation.document_id,
        user_id=user_id,
        db=db,
    )

    if relation and relation.relation_type == "gerente":
        raise HTTPException(status_code=403, detail="Gerentes do documento não podem avaliar respostas.")

    existing_evaluation = get_evaluation_by_message(message_id=message_id, db=db)

    if existing_evaluation:
        raise HTTPException(status_code=409, detail="Esta resposta já foi avaliada.")

    created_evaluation = create_evaluation(
        document_id=conversation.document_id,
        conversation_id=conversation.id,
        message_id=message.id,
        user_id=user_id,
        rating=evaluation.rating,
        comment=evaluation.comment,
        found_answer=evaluation.found_answer if evaluation.found_answer is not None else message.answered,
        db=db,
    )

    refresh_panel_metrics(document_id=conversation.document_id, db=db)

    return {
        "message": "Avaliação registrada.",
        "evaluation": {
            "id": created_evaluation.id,
            "document_id": created_evaluation.document_id,
            "conversation_id": created_evaluation.conversation_id,
            "message_id": created_evaluation.message_id,
            "rating": created_evaluation.rating,
            "comment": created_evaluation.comment,
            "found_answer": created_evaluation.found_answer,
            "created_at": created_evaluation.created_at,
        },
    }
