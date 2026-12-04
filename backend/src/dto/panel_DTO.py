from dto.document_DTO import document_panel_DTO
from dto.chat_DTO import conversation_DTO
from dto.evaluation_DTO import evaluation_manager_DTO, evaluation_owner_DTO
from dto.glossary_DTO import glossary_DTO
from models_view.doc_model_view import Doc
from models_view.panel_model_view import (
    DocumentEvaluation,
    DocumentPanel,
    GlossaryTerm,
    PanelFrequentQuestion,
)


def panel_metrics_DTO(panel: DocumentPanel) -> dict:
    return {
        "rag_accuracy": panel.rag_accuracy,
        "answer_rate": panel.answer_rate,
        "average_rating": panel.average_rating,
        "evaluation_score": panel.evaluation_score,
        "total_questions": panel.total_questions,
        "answered_questions": panel.answered_questions,
        "unanswered_questions": panel.unanswered_questions,
        "total_evaluations": panel.total_evaluations,
        "rag_rebuild_status": panel.rag_rebuild_status,
        "last_rebuilt_at": panel.last_rebuilt_at,
    }


def processing_DTO(job) -> dict | None:
    if not job:
        return None

    return {
        "status": job.status,
        "stage": job.stage,
        "message": job.message,
        "progress_percent": job.progress_percent,
        "processed_pages": job.processed_pages,
        "total_pages": job.total_pages,
        "processed_chunks": job.processed_chunks,
        "total_chunks": job.total_chunks,
        "ocr_pages": job.ocr_pages,
        "is_rebuild": job.is_rebuild,
        "started_at": job.started_at,
        "updated_at": job.updated_at,
        "finished_at": job.finished_at,
    }


def frequent_question_DTO(question: PanelFrequentQuestion) -> dict:
    return {
        "id": question.id,
        "question": question.question,
        "question_type": question.question_type,
        "occurrences": question.occurrences,
        "answered_count": question.answered_count,
        "last_asked_at": question.last_asked_at,
    }


def frequent_question_detail_DTO(question: PanelFrequentQuestion, conversations: list) -> dict:
    return {
        "question": frequent_question_DTO(question),
        "conversations": [
            conversation_DTO(conversation=conversation, messages=conversation.messages)
            for conversation in conversations
        ],
    }


def panel_owner_DTO(
    doc: Doc,
    panel: DocumentPanel,
    frequent_questions: list[PanelFrequentQuestion],
    evaluations: list[DocumentEvaluation],
    glossary: list[GlossaryTerm],
    processing: dict | None = None,
) -> dict:
    return {
        "document": document_panel_DTO(doc),
        "access_type": "owner",
        "metrics": panel_metrics_DTO(panel),
        "processing": processing,
        "frequent_questions": [frequent_question_DTO(question) for question in frequent_questions],
        "evaluations": [evaluation_owner_DTO(evaluation) for evaluation in evaluations],
        "glossary": [glossary_DTO(term) for term in glossary],
    }


def panel_manager_DTO(
    doc: Doc,
    panel: DocumentPanel,
    frequent_questions: list[PanelFrequentQuestion],
    evaluations: list[DocumentEvaluation],
    glossary: list[GlossaryTerm],
    processing: dict | None = None,
) -> dict:
    return {
        "document": document_panel_DTO(doc),
        "access_type": "gerente",
        "metrics": panel_metrics_DTO(panel),
        "processing": processing,
        "frequent_questions": [frequent_question_DTO(question) for question in frequent_questions],
        "evaluations": [evaluation_manager_DTO(evaluation) for evaluation in evaluations],
        "glossary": [glossary_DTO(term) for term in glossary],
    }
