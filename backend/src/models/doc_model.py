from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func, select

from schemas.doc_schema import Document_Content, Document_Update

from models_view.doc_model_view import (
    Doc,
    Doc_chunk,
    Doc_permission,
    Document_User_Relations,
    DocumentProcessingJob,
)

from exceptions.doc_exception import Doc_Id_Exists


def does_uuid_already_exists(id: UUID, db: Session):
    doc = db.get(Doc, id)
    if doc:
        raise Doc_Id_Exists(f"Document with id {id} already exists.")

def get_doc_permission(doc_id: UUID, db: Session):
    stmt = select(Doc_permission).where(Doc_permission.doc_id == doc_id)
    permission = db.scalars(stmt).first()
    return permission

def get_permission_by_admin_code(admin_code: int, db: Session):
    stmt = select(Doc_permission).where(Doc_permission.admin_code==admin_code)

    permission = db.scalars(stmt).first()

    return permission

def get_permission_by_view_code(view_code: int, db: Session):
    stmt = select(Doc_permission).where(Doc_permission.view_code==view_code)

    permission = db.scalars(stmt).first()

    return permission

def salvar_permissoes_document(id_document: UUID, owner_id: UUID, doc_config: Document_Content, db: Session, admin_code: int, view_code: int):
    new_permission_doc = Doc_permission(
        doc_id=id_document,
        owner_id=owner_id,
        # Acesso sempre restrito a dono/gerente/visualizador com código.
        permission_type='only_chosen',
        admin_code=admin_code,
        view_code=view_code
    )

    db.add(new_permission_doc)
    db.commit()

    return new_permission_doc

def salvar_documento(id: UUID, filename: str, description: str, file_path: str, status: str, db: Session):
    new_document = Doc(
        id=id,
        title=filename,
        description=description,
        file_path=file_path,
        status=status
    )

    db.add(new_document)
    db.commit()
    db.refresh(new_document)
    return new_document

def save_relations(doc_relation_users: Document_User_Relations, db: Session):
    db.add_all(doc_relation_users)
    db.commit()

    return "Concluído"

def get_document(doc_id: UUID | str, db: Session) -> Doc | None:
    return db.get(Doc, doc_id)


def get_processing_job(doc_id: UUID | str, db: Session) -> DocumentProcessingJob | None:
    stmt = select(DocumentProcessingJob).where(DocumentProcessingJob.document_id == doc_id)
    return db.scalars(stmt).first()


def get_or_create_processing_job(
    doc_id: UUID | str,
    db: Session,
    is_rebuild: bool = False,
) -> DocumentProcessingJob:
    job = get_processing_job(doc_id=doc_id, db=db)

    if job is None:
        job = DocumentProcessingJob(document_id=doc_id, is_rebuild=is_rebuild)
        db.add(job)
    else:
        job.status = "processando"
        job.stage = "iniciando"
        job.message = None
        job.is_rebuild = is_rebuild
        job.total_pages = 0
        job.processed_pages = 0
        job.ocr_pages = 0
        job.total_chunks = 0
        job.processed_chunks = 0
        job.progress_percent = 0.0
        job.started_at = datetime.now(timezone.utc)
        job.finished_at = None

    db.commit()
    db.refresh(job)
    return job


def update_processing_job(job: DocumentProcessingJob, db: Session, **changes) -> DocumentProcessingJob:
    for field, value in changes.items():
        setattr(job, field, value)

    db.commit()
    db.refresh(job)
    return job


def get_documents_shared_with_user(user_id: UUID, db: Session):
    stmt = (
        select(Doc, Document_User_Relations.relation_type)
        .join(Document_User_Relations, Document_User_Relations.document_id == Doc.id)
        .where(Document_User_Relations.user_id == user_id)
    )
    return db.execute(stmt).all()


def get_document_chunk_stats(doc_id: UUID, db: Session):
    stmt = (
        select(
            func.count(Doc_chunk.id),
            func.count(func.distinct(Doc_chunk.page_number)),
            func.max(Doc_chunk.page_number),
            func.coalesce(func.sum(func.length(Doc_chunk.chunk_text)), 0),
        )
        .where(Doc_chunk.document_id == doc_id)
    )
    return db.execute(stmt).one()


def save_document_user_relation(doc_id: UUID, user_id: UUID, relation_type: str, db: Session):
    relation = Document_User_Relations(
        document_id=doc_id,
        user_id=user_id,
        relation_type=relation_type,
    )

    db.add(relation)
    db.commit()
    db.refresh(relation)

    return relation


def save_document_chunks(doc: Doc, chunks: list[Doc_chunk], db: Session):
    db.add_all(chunks)
    doc.status = "concluido"
    doc.error_message = None
    db.commit()

    return "Concluído"


def delete_document_chunks(document_id: UUID, db: Session, commit: bool = True):
    stmt = select(Doc_chunk).where(Doc_chunk.document_id == document_id)
    chunks = db.scalars(stmt).all()

    for chunk in chunks:
        db.delete(chunk)

    if commit:
        db.commit()

    return len(chunks)


def save_document_processing_failed(doc: Doc, exc: Exception, db: Session):
    doc.status = "falhou"
    doc.error_message = str(exc)
    db.commit()


def document_owner(doc_id: UUID, user_id: UUID, db: Session):
    stmt = (
        select(Doc)
        .join(Doc.document_permission)
        .where(Doc_permission.owner_id == user_id)
        .where(Doc.id == doc_id)
    )
    doc = db.scalars(stmt).first()
    return doc


def get_all_documents_from_owner(id_user: UUID, db: Session):
    stmt = (
        select(Doc)
        .join(Doc.document_permission)
        .where(Doc_permission.owner_id == id_user)
    )
    docs = db.scalars(stmt).all()
    return docs


def get_document_user_relations(doc_id: UUID, db: Session):
    stmt = select(Document_User_Relations).where(Document_User_Relations.document_id == doc_id)
    return db.scalars(stmt).all()

def get_user_relation_with_document(doc_id: UUID, user_id: UUID, db: Session):
    stmt = select(Document_User_Relations).where(Document_User_Relations.document_id == doc_id).where(Document_User_Relations.user_id == user_id)
    user_doc_relation = db.scalars(stmt).first()
    return user_doc_relation

def delete_doc_from_owner(doc: Doc, db: Session):
    db.delete(doc)
    db.commit()
    return doc


def patch_doc_of_owner(doc_id: UUID, doc_atualizar: Document_Update, db: Session):
    doc = db.get(Doc, doc_id)
    if not doc:
        return None

    changes = doc_atualizar.model_dump(exclude_unset=True)

    if changes.get("title") is not None:
        doc.title = changes["title"]

    if changes.get("description") is not None:
        doc.description = changes["description"]

    if changes.get("permission_type") is not None and doc.document_permission:
        doc.document_permission.permission_type = "only_chosen"

    db.commit()
    db.refresh(doc)
    return doc

def patch_doc_permission_of_owner(doc_id: UUID, doc_atualizar: Document_Content, db: Session):
    stmt = select(Doc_permission).where(Doc_permission.doc_id == doc_id)
    doc_permission_db = db.scalars(stmt).first()

    if not doc_permission_db:
        return None

    doc_permission_db.permission_type = "only_chosen"

    db.commit()
    db.refresh(doc_permission_db)
    return doc_permission_db

def delete_doc_user_relations_of_owner(doc_id: UUID, db: Session):
    stmt = select(Document_User_Relations).where(Document_User_Relations.document_id == doc_id)
    users_relations = db.scalars(stmt).all()

    for relation in users_relations:
        db.delete(relation)
    db.commit()

    return users_relations
