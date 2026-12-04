import uuid
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, CheckConstraint, UniqueConstraint, func
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import UUID, ENUM, ARRAY
from config.database import Base

class Doc(Base):
    __tablename__ = "documents"

    id = Column(UUID, primary_key=True, default=uuid.uuid4, index=True, unique=True)
    title = Column(String, nullable=False, unique=False)
    description = Column(String, nullable=False, unique=False)
    status = Column(ENUM('processando', 'concluido', 'falhou', name="doc_status"))
    file_path = Column(String, nullable=False, unique=True)
    error_message = Column(String, nullable=True)

    chunks = relationship("Doc_chunk", back_populates="document", cascade="all, delete-orphan")
    document_permission = relationship("Doc_permission", back_populates="document", uselist=False, cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="documents_table", passive_deletes=True)
    panel = relationship("DocumentPanel", back_populates="document", uselist=False, cascade="all, delete-orphan")
    evaluations = relationship("DocumentEvaluation", back_populates="document", cascade="all, delete-orphan")
    glossary_terms = relationship("GlossaryTerm", back_populates="document", cascade="all, delete-orphan")
    ai_config = relationship("DocumentAIConfig", back_populates="document", uselist=False, cascade="all, delete-orphan")
    processing_job = relationship("DocumentProcessingJob", back_populates="document", uselist=False, cascade="all, delete-orphan")

class Doc_permission(Base):
    __tablename__ = "documents_permissions"

    id = Column(UUID, primary_key=True, default=uuid.uuid4, index=True)
    doc_id = Column(UUID, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    owner_id = Column(UUID, ForeignKey("users.id"), nullable=False, index=True)
    permission_type = Column(ENUM('public', 'only_chosen', name = "doc_permission_type")) #Public, only_chosen,
    
    admin_code = Column(Integer, nullable=False, unique=True) # Gerar código aleatório
    view_code = Column(Integer, nullable=False, unique=True) # Gerar código aleatório
    document = relationship("Doc", back_populates="document_permission")
    owner = relationship("User", back_populates="document_relation_permission")


class Document_User_Relations(Base): 
    __tablename__ = "document_user_relations"

    id = Column(UUID(as_uuid=True), primary_key=True, unique=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    relation_type = Column(ENUM("gerente", "visualizador", name="doc_user_relation_type"))

    __table_args__ = (
        UniqueConstraint("document_id", "user_id", name="uq_document_user_relation"),
    )

    user_relations = relationship("User", back_populates="document_user_relations")

class Doc_chunk(Base):
    __tablename__ = "document_chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)

  # O pedaço de texto fatiado do PDF (ex: 500 a 1000 tokens)
    chunk_text = Column(Text, nullable=False)

    page_number = Column(Integer, nullable=False)
  # Metadados úteis para o RAG (número da página, índice do chunk)
    chunk_index = Column(Integer, nullable=True)

  # Vetor de embeddings gerado pelo modelo (ex: OpenAI text-embedding-3-small usa 1536 dimensões)
  # Ajuste o tamanho (1536) conforme o modelo de embedding que você for utilizar
    embedding = Column(Vector(768), nullable=False) 

  # Relacionamento
    document = relationship("Doc", back_populates="chunks")


class DocumentProcessingJob(Base):
    __tablename__ = "document_processing_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    # processando | concluido | falhou
    status = Column(String, nullable=False, default="processando")
    # iniciando | extraindo | dividindo | gerando_embeddings | salvando | concluido | falhou
    stage = Column(String, nullable=False, default="iniciando")
    message = Column(String(500), nullable=True)
    is_rebuild = Column(Boolean, nullable=False, default=False)

    total_pages = Column(Integer, nullable=False, default=0)
    processed_pages = Column(Integer, nullable=False, default=0)
    ocr_pages = Column(Integer, nullable=False, default=0)
    total_chunks = Column(Integer, nullable=False, default=0)
    processed_chunks = Column(Integer, nullable=False, default=0)
    progress_percent = Column(Float, nullable=False, default=0.0)

    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)

    document = relationship("Doc", back_populates="processing_job")