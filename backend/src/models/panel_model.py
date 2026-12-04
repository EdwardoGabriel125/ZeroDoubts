import logging
import threading
from collections import defaultdict
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any
from uuid import UUID

import numpy as np
from sqlalchemy import delete, func, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, selectinload

from models_view.chat_model_view import Conversation, Message
from models_view.panel_model_view import (
    DocumentAIConfig,
    DocumentEvaluation,
    DocumentPanel,
    GlossaryTerm,
    PanelFrequentQuestion,
)
from utils.answer_utils import is_not_found_answer, normalize_for_match

logger = logging.getLogger("zerodoubts.panel")

FREQUENT_QUESTION_SIMILARITY_THRESHOLD = 0.80
FREQUENT_QUESTION_TEXT_SIMILARITY_THRESHOLD = 0.82
FREQUENT_QUESTION_EMBEDDING_CACHE_LIMIT = 2000

_question_embedding_cache: dict[str, Any] = {}
_question_embedding_lock = threading.Lock()


def _get_question_embeddings(questions: list[str]) -> dict[str, Any] | None:
    """Gera (com cache) os embeddings das perguntas para agrupar semelhantes."""

    unique_questions = [question for question in dict.fromkeys(questions) if question]
    if not unique_questions:
        return {}

    with _question_embedding_lock:
        cached = {
            question: _question_embedding_cache[question]
            for question in unique_questions
            if question in _question_embedding_cache
        }

    missing = [question for question in unique_questions if question not in cached]
    if missing:
        try:
            # Import tardio para evitar ciclo com doc_service_task.
            from services.doc_service_task import get_embed_model

            vectors = get_embed_model().encode(missing, normalize_embeddings=True)
        except Exception:
            logger.exception(
                "Falha ao gerar embeddings das perguntas frequentes; usando comparação textual."
            )
            return None

        with _question_embedding_lock:
            if len(_question_embedding_cache) + len(missing) > FREQUENT_QUESTION_EMBEDDING_CACHE_LIMIT:
                _question_embedding_cache.clear()

            for question, vector in zip(missing, vectors):
                _question_embedding_cache[question] = vector

            cached.update({question: _question_embedding_cache[question] for question in missing})

    return cached


def _question_similarity(question: str, other: str, embeddings: dict[str, Any] | None) -> tuple[float, float]:
    """Retorna (score, limiar) para comparar duas perguntas.

    O limiar depende da técnica usada: embeddings e comparação textual têm
    escalas diferentes. Comparar apenas com o próprio texto (score 1.0) é
    evitado pelo agrupamento, que só olha pares de perguntas distintas.
    """

    if embeddings:
        question_embedding = embeddings.get(question)
        other_embedding = embeddings.get(other)

        if question_embedding is not None and other_embedding is not None:
            return (
                float(np.dot(question_embedding, other_embedding)),
                FREQUENT_QUESTION_SIMILARITY_THRESHOLD,
            )

    # Fallback textual caso o modelo de embeddings não esteja disponível.
    return (
        SequenceMatcher(None, normalize_for_match(question), normalize_for_match(other)).ratio(),
        FREQUENT_QUESTION_TEXT_SIMILARITY_THRESHOLD,
    )


def _cluster_similar_questions(
    questions: list[str],
    embeddings: dict[str, Any] | None,
) -> list[list[str]]:
    """Agrupa perguntas semelhantes usando union-find.

    O agrupamento é transitivo: se A é parecida com B e B com C, as três caem
    no mesmo grupo mesmo que A e C não atinjam o limiar diretamente. Isso é
    importante para variações incrementais da mesma pergunta ("...?", "...?
    Ein?", "...? Ein? EIN EIN?").
    """

    parent = {question: question for question in questions}

    def find(question: str) -> str:
        root = question
        while parent[root] != root:
            root = parent[root]

        while parent[question] != question:
            next_question = parent[question]
            parent[question] = root
            question = next_question

        return root

    def union(first: str, second: str) -> None:
        first_root = find(first)
        second_root = find(second)
        if first_root != second_root:
            parent[second_root] = first_root

    for index, question in enumerate(questions):
        for other in questions[index + 1 :]:
            score, threshold = _question_similarity(question, other, embeddings)
            if score >= threshold:
                union(question, other)

    clusters: dict[str, list[str]] = defaultdict(list)
    for question in questions:
        clusters[find(question)].append(question)

    return list(clusters.values())


def _counts_as_answered(message: Message) -> bool:
    return message.answered is True and not is_not_found_answer(message.content)


def get_document_panel(document_id: UUID, db: Session):
    stmt = select(DocumentPanel).where(DocumentPanel.document_id == document_id)
    panel = db.scalars(stmt).first()

    return panel


def get_or_create_document_panel(document_id: UUID, db: Session):
    panel = get_document_panel(document_id=document_id, db=db)

    if panel:
        return panel

    panel = DocumentPanel(document_id=document_id)
    db.add(panel)
    db.commit()
    db.refresh(panel)

    return panel


def refresh_panel_metrics(document_id: UUID, db: Session):
    total_questions = db.scalar(
        select(func.count(Message.id))
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.document_id == document_id)
        .where(Message.role == "user")
    ) or 0

    total_answers = db.scalar(
        select(func.count(Message.id))
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.document_id == document_id)
        .where(Message.role == "assistant")
    ) or 0

    answered_questions = db.scalar(
        select(func.count(Message.id))
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.document_id == document_id)
        .where(Message.role == "assistant")
        .where(Message.answered.is_(True))
    ) or 0

    unanswered_questions = db.scalar(
        select(func.count(Message.id))
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.document_id == document_id)
        .where(Message.role == "assistant")
        .where(Message.answered.is_(False))
    ) or 0

    total_evaluations = db.scalar(
        select(func.count(DocumentEvaluation.id))
        .where(DocumentEvaluation.document_id == document_id)
    ) or 0

    average_rating = db.scalar(
        select(func.avg(DocumentEvaluation.rating))
        .where(DocumentEvaluation.document_id == document_id)
    )

    panel = get_or_create_document_panel(document_id=document_id, db=db)

    panel.total_questions = total_questions
    panel.answered_questions = answered_questions
    panel.unanswered_questions = unanswered_questions
    panel.total_evaluations = total_evaluations
    panel.rag_accuracy = round(answered_questions / total_answers, 4) if total_answers else 0.0
    panel.answer_rate = round(answered_questions / total_questions, 4) if total_questions else 0.0
    panel.average_rating = round(float(average_rating), 2) if average_rating is not None else 0.0
    panel.evaluation_score = round(panel.average_rating / 5, 4) if panel.average_rating else 0.0

    db.commit()
    db.refresh(panel)

    return panel


def refresh_frequent_questions(document_id: UUID, db: Session):
    # Várias requisições de /panel podem rodar ao mesmo tempo (polling,
    # atualização manual, etc.). O lock por documento serializa o refresh e
    # evita que duas transações tentem inserir a mesma pergunta. Ele é liberado
    # automaticamente no commit/rollback.
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:key)::bigint)"),
        {"key": str(document_id)},
    )

    conversations = db.scalars(
        select(Conversation)
        .where(Conversation.document_id == document_id)
        .options(selectinload(Conversation.messages))
    ).all()

    stats: dict[str, dict] = defaultdict(
        lambda: {
            "occurrences": 0,
            "answered_count": 0,
            "first_asked_at": None,
            "last_asked_at": None,
        }
    )

    for conversation in conversations:
        messages = conversation.messages
        for index, message in enumerate(messages):
            if message.role != "user":
                continue

            question = (message.content or "").strip()[:500]
            if not question:
                continue

            entry = stats[question]
            entry["occurrences"] += 1

            if message.created_at and (
                entry["first_asked_at"] is None or message.created_at < entry["first_asked_at"]
            ):
                entry["first_asked_at"] = message.created_at

            if message.created_at and (
                entry["last_asked_at"] is None or message.created_at > entry["last_asked_at"]
            ):
                entry["last_asked_at"] = message.created_at

            for next_message in messages[index + 1:]:
                if next_message.role == "assistant":
                    if _counts_as_answered(next_message):
                        entry["answered_count"] += 1
                    break

    if not stats:
        db.execute(delete(PanelFrequentQuestion).where(PanelFrequentQuestion.document_id == document_id))
        db.commit()
        return []

    # Agrupamos apenas as perguntas que ainda aparecem nas conversas atuais.
    # Assim uma pergunta antiga removida não "ressuscita" apenas porque outra
    # parecida foi feita. As contagens são sempre recalculadas do zero a partir
    # das conversas, nunca a partir dos valores antigos da tabela.
    unique_questions = list(stats.keys())
    embeddings = _get_question_embeddings(unique_questions)
    clusters = _cluster_similar_questions(unique_questions, embeddings)

    grouped: dict[str, dict] = {}

    for cluster in clusters:
        # A pergunta canônica é a versão mais antiga do grupo. Isso mantém o
        # texto original que o usuário viu primeiro e é determinístico entre
        # refreshes.
        canonical = min(
            cluster,
            key=lambda question: (
                stats[question]["first_asked_at"] or datetime.min.replace(tzinfo=timezone.utc),
                -stats[question]["occurrences"],
                question,
            ),
        )

        group = {
            "occurrences": 0,
            "answered_count": 0,
            "first_asked_at": None,
            "last_asked_at": None,
        }

        for question in cluster:
            entry = stats[question]
            group["occurrences"] += entry["occurrences"]
            group["answered_count"] += entry["answered_count"]

            for field in ("first_asked_at", "last_asked_at"):
                value = entry[field]
                current = group[field]

                if value and (
                    current is None
                    or (value < current if field == "first_asked_at" else value > current)
                ):
                    group[field] = value

        grouped[canonical] = group

    ordered_questions = sorted(
        grouped.items(),
        key=lambda item: (
            item[1]["occurrences"],
            item[1]["answered_count"],
            item[1]["last_asked_at"] or datetime.min.replace(tzinfo=timezone.utc),
        ),
        reverse=True,
    )[:20]

    rows = [
        {
            "document_id": document_id,
            "question": question,
            "question_type": "respondida" if entry["answered_count"] > 0 else "sem_resposta",
            "occurrences": entry["occurrences"],
            "answered_count": entry["answered_count"],
            "last_asked_at": entry["last_asked_at"],
        }
        for question, entry in ordered_questions
    ]

    # Atualiza as perguntas existentes e insere as novas em uma única operação.
    insert_stmt = pg_insert(PanelFrequentQuestion).values(rows)
    db.execute(
        insert_stmt.on_conflict_do_update(
            constraint="uq_panel_frequent_question",
            set_={
                "question_type": insert_stmt.excluded.question_type,
                "occurrences": insert_stmt.excluded.occurrences,
                "answered_count": insert_stmt.excluded.answered_count,
                "last_asked_at": insert_stmt.excluded.last_asked_at,
            },
        )
    )

    # Remove perguntas que deixaram de existir (ex.: conversa apagada).
    kept_questions = [question for question, _ in ordered_questions]
    db.execute(
        delete(PanelFrequentQuestion)
        .where(PanelFrequentQuestion.document_id == document_id)
        .where(PanelFrequentQuestion.question.notin_(kept_questions))
    )

    db.commit()

    return get_frequent_questions(document_id=document_id, db=db)


def get_frequent_questions(document_id: UUID, db: Session, limit: int = 20):
    stmt = (
        select(PanelFrequentQuestion)
        .where(PanelFrequentQuestion.document_id == document_id)
        .order_by(PanelFrequentQuestion.occurrences.desc())
        .limit(limit)
    )
    questions = db.scalars(stmt).all()

    return questions


def get_frequent_question(document_id: UUID, question_id: UUID, db: Session):
    stmt = (
        select(PanelFrequentQuestion)
        .where(PanelFrequentQuestion.id == question_id)
        .where(PanelFrequentQuestion.document_id == document_id)
    )
    question = db.scalars(stmt).first()

    return question


def get_conversations_by_question(document_id: UUID, question: str, db: Session):
    stmt = (
        select(Conversation)
        .join(Conversation.messages)
        .where(Conversation.document_id == document_id)
        .where(Message.role == "user")
        .where(func.trim(Message.content) == question)
        .options(selectinload(Conversation.messages))
    )
    conversations = db.scalars(stmt).unique().all()

    return conversations


def get_ai_config(document_id: UUID, db: Session):
    stmt = select(DocumentAIConfig).where(DocumentAIConfig.document_id == document_id)
    ai_config = db.scalars(stmt).first()

    return ai_config


def get_or_create_ai_config(document_id: UUID, db: Session):
    ai_config = get_ai_config(document_id=document_id, db=db)

    if ai_config:
        return ai_config

    ai_config = DocumentAIConfig(document_id=document_id)
    db.add(ai_config)
    db.commit()
    db.refresh(ai_config)

    return ai_config


def update_ai_config(ai_config: DocumentAIConfig, changes: dict, db: Session):
    for field, value in changes.items():
        setattr(ai_config, field, value)

    db.commit()
    db.refresh(ai_config)

    return ai_config


def create_glossary_term(document_id: UUID, term: str, definition: str | None, db: Session):
    glossary_term = GlossaryTerm(
        document_id=document_id,
        term=term.strip(),
        definition=definition.strip() if definition else None,
    )

    db.add(glossary_term)
    db.commit()
    db.refresh(glossary_term)

    return glossary_term


def get_glossary_terms(document_id: UUID, db: Session):
    stmt = (
        select(GlossaryTerm)
        .where(GlossaryTerm.document_id == document_id)
        .order_by(GlossaryTerm.term)
    )
    terms = db.scalars(stmt).all()

    return terms


def get_glossary_for_prompt(document_id: UUID, db: Session):
    terms = get_glossary_terms(document_id=document_id, db=db)

    return [
        f"{term.term}={term.definition}" if term.definition else term.term
        for term in terms
    ]


def create_evaluation(
    document_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    user_id: UUID,
    rating: int,
    comment: str | None,
    found_answer: bool | None,
    db: Session,
):
    evaluation = DocumentEvaluation(
        document_id=document_id,
        conversation_id=conversation_id,
        message_id=message_id,
        user_id=user_id,
        rating=rating,
        comment=comment.strip() if comment else None,
        found_answer=found_answer,
    )

    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)

    return evaluation


def get_evaluations(document_id: UUID, db: Session):
    stmt = (
        select(DocumentEvaluation)
        .where(DocumentEvaluation.document_id == document_id)
        .options(
            selectinload(DocumentEvaluation.user),
            selectinload(DocumentEvaluation.message)
            .selectinload(Message.conversation)
            .selectinload(Conversation.messages),
        )
        .order_by(DocumentEvaluation.created_at.desc())
    )
    evaluations = db.scalars(stmt).all()

    return evaluations


def get_evaluation_by_message(message_id: UUID, db: Session):
    stmt = select(DocumentEvaluation).where(DocumentEvaluation.message_id == message_id)
    evaluation = db.scalars(stmt).first()

    return evaluation


def get_message_for_evaluation(message_id: UUID, db: Session):
    stmt = (
        select(Message, Conversation)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Message.id == message_id)
    )
    row = db.execute(stmt).first()

    return row


def update_panel_rebuild_status(
    document_id: UUID,
    status: str,
    db: Session,
    is_rebuild: bool = False,
):
    panel = get_or_create_document_panel(document_id=document_id, db=db)

    panel.rag_rebuild_status = status
    # last_rebuilt_at só faz sentido para um rebuild manual. No primeiro
    # processamento (upload) o RAG é construído, não reprocessado.
    if status == "concluido" and is_rebuild:
        panel.last_rebuilt_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(panel)

    return panel
