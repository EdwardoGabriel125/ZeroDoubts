import uuid
from config.database import Base
from sqlalchemy import Column, String
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID  # Específico para UUID no Postgres


class User(Base):
  __tablename__ = "users"

  # Chave primária UUID gerada automaticamente
  id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
  name = Column(String, nullable=False)
  email = Column(String, unique=True, index=True, nullable=False)
  password = Column(String, nullable=False)

  document_relation_permission = relationship("Doc_permission", back_populates="owner")
  document_user_relations = relationship("Document_User_Relations", back_populates="user_relations")

  conversations = relationship("Conversation", back_populates="users_table", passive_deletes=True)
  document_evaluations = relationship("DocumentEvaluation", back_populates="user", passive_deletes=True)