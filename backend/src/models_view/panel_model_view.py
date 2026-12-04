import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from config.database import Base


class DocumentPanel(Base):
    __tablename__ = "document_panels"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Métricas de eficácia do RAG. Ficam persistidas para o painel não recalcular tudo a cada leitura.
    rag_accuracy = Column(Float, nullable=False, default=0.0)
    answer_rate = Column(Float, nullable=False, default=0.0)
    average_rating = Column(Float, nullable=False, default=0.0)
    evaluation_score = Column(Float, nullable=False, default=0.0)
    total_questions = Column(Integer, nullable=False, default=0)
    answered_questions = Column(Integer, nullable=False, default=0)
    unanswered_questions = Column(Integer, nullable=False, default=0)
    total_evaluations = Column(Integer, nullable=False, default=0)

    rag_rebuild_status = Column(String, nullable=False, default="idle")
    last_rebuilt_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    document = relationship("Doc", back_populates="panel")


class PanelFrequentQuestion(Base):
    __tablename__ = "panel_frequent_questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(String(500), nullable=False)
    question_type = Column(String, nullable=False, default="respondida")
    occurrences = Column(Integer, nullable=False, default=0)
    answered_count = Column(Integer, nullable=False, default=0)
    last_asked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("document_id", "question", name="uq_panel_frequent_question"),
    )


class DocumentEvaluation(Base):
    __tablename__ = "document_evaluations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)
    comment = Column(String(300), nullable=True)
    found_answer = Column(Boolean, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    document = relationship("Doc", back_populates="evaluations")
    conversation = relationship("Conversation", back_populates="evaluations")
    message = relationship("Message", back_populates="evaluation")
    user = relationship("User", back_populates="document_evaluations")

    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_document_evaluation_rating"),
    )


class GlossaryTerm(Base):
    __tablename__ = "document_glossary_terms"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    term = Column(String(200), nullable=False)
    definition = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    document = relationship("Doc", back_populates="glossary_terms")

    __table_args__ = (
        UniqueConstraint("document_id", "term", name="uq_document_glossary_term"),
    )


class DocumentAIConfig(Base):
    __tablename__ = "document_ai_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Tom da IA: formal, coloquial, meio_termo ou personalizado.
    tone = Column(String, nullable=False, default="formal")
    custom_tone_prompt = Column(Text, nullable=True)
    business_context = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    document = relationship("Doc", back_populates="ai_config")
