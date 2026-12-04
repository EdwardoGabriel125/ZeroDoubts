import os
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from config.database import get_db
from config.limits import MAX_PDF_PAGES, MAX_PDF_SIZE_BYTES, MAX_PDF_SIZE_MB
from dto.document_DTO import document_manager_DTO, document_owner_DTO
from exceptions.doc_exception import Doc_Id_Exists
from middlewares.auth_middleware import get_current_user
from middlewares.doc_middleware import id_owner_document_check, owner_or_relation_document_check
from models.doc_model import (
    delete_doc_from_owner,
    does_uuid_already_exists,
    get_document,
    get_document_user_relations,
    salvar_documento,
)
from models.panel_model import update_panel_rebuild_status
from models_view.auth_model_view import User
from models_view.doc_model_view import Doc
from schemas.doc_schema import Document_Content, Document_Update, Join_Document
from services.doc_service_task import (
    count_pdf_pages_from_bytes,
    enqueue_document_processing,
    get_all_documents,
    get_document_extraction_status,
    get_shared_documents,
    join_document_by_code,
    delete_doc,
    patch_doc,
    save_user_doc_relations,
    save_doc_permissions,
    validate_permission_users,
)

router = APIRouter(
    prefix='/document',
    tags=["Documento"],
    dependencies=[Depends(get_current_user)]
)

DEFAULT_UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(DEFAULT_UPLOAD_DIR)))


def validate_pdf_page_limit(page_count: int):
    if page_count > MAX_PDF_PAGES:
        raise HTTPException(
            413,
            f"PDF com {page_count} páginas. O limite é {MAX_PDF_PAGES} páginas.",
        )


@router.post("/upload")
def upload_document(
    doc_config: Annotated[Document_Content, Form()],
    background_tasks: BackgroundTasks,
    doc_upload: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    is_pdf = doc_upload.content_type == "application/pdf" or (doc_upload.filename is not None and doc_upload.filename.lower().endswith(".pdf"))
    if not is_pdf:
        raise HTTPException(400, "Envie um arquivo '.pdf'")

    raw_bytes = doc_upload.file.read()
    if not raw_bytes:
        raise HTTPException(400, "Seu arquivo não pôde ser lido.")

    if len(raw_bytes) > MAX_PDF_SIZE_BYTES:
        limite_mb = MAX_PDF_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(413, f"Arquivo muito grande. O limite é {limite_mb} MB.")

    try:
        page_count = count_pdf_pages_from_bytes(raw_bytes)
    except Exception:
        raise HTTPException(400, "Não foi possível ler o PDF. Verifique se o arquivo é válido.")

    validate_pdf_page_limit(page_count)

    doc_id = uuid4()
    try:
        does_uuid_already_exists(id=doc_id, db=db)
    except Doc_Id_Exists:
        raise HTTPException(409, "Conflito ao gerar ID do documento. Tente novamente.")

    validate_permission_users(
        id_owner=user.id,
        admin_users=doc_config.admin_permission_users,
        view_users=doc_config.view_permission_users,
        db=db,
    )

    saved_path = UPLOAD_DIR / f"{doc_id}.pdf"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_path.write_bytes(raw_bytes)

    try:
        salvar_documento(
            id=doc_id,
            filename=doc_config.title or doc_upload.filename,
            description=doc_config.description,
            file_path=str(saved_path.resolve()),
            status="processando",
            db=db,
        )

        saved_doc_permission = save_doc_permissions(id_document=doc_id, id_owner=user.id, doc_config=doc_config, db=db)

        save_user_doc_relations(doc_id=doc_id, 
                                admin_users=doc_config.admin_permission_users, 
                                view_users=doc_config.view_permission_users, 
                                db=db)
    except Exception:
        db.rollback()
        created_doc = get_document(doc_id=doc_id, db=db)

        if created_doc:
            delete_doc_from_owner(doc=created_doc, db=db)

        if saved_path.exists():
            saved_path.unlink()

        raise

    # Deixa o painel consistente desde o primeiro instante do upload. O
    # process_document mantém esse status e só preenche last_rebuilt_at quando
    # for um rebuild manual.
    update_panel_rebuild_status(
        document_id=doc_id,
        status="processando",
        db=db,
        is_rebuild=False,
    )

    enqueue_document_processing(doc_id=doc_id, file_path=str(saved_path.resolve()), background_tasks=background_tasks)

    return {
        "document_id": doc_id,
        "filename": doc_config.title or doc_upload.filename,
        "status": "processando",
        "admin_code": saved_doc_permission.admin_code,
        "view_code": saved_doc_permission.view_code,
    }


@router.post("/join")
def join_document(join_config: Join_Document, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return join_document_by_code(code=join_config.code, user_id=user.id, db=db)


@router.get("/all")
def retrieve_all_documents_infos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    all_docs = get_all_documents(id_user=user.id, db=db)
    return [
        {
            "id": doc.id,
            "title": doc.title,
            "status": doc.status,
            "description": doc.description,
            "error_message": doc.error_message,
            "admin_code": doc.document_permission.admin_code,
            "view_code": doc.document_permission.view_code,
            "permission_type": doc.document_permission.permission_type,
        }
        for doc in all_docs
    ]


@router.get("/shared")
def retrieve_shared_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_shared_documents(id_user=user.id, db=db)


@router.get("/limits")
def retrieve_document_limits():
    return {
        "max_pdf_size_mb": MAX_PDF_SIZE_MB,
        "max_pdf_pages": MAX_PDF_PAGES,
    }


@router.get("/{doc_id}")
def retrieve_document_info(doc_id: UUID, access=Depends(owner_or_relation_document_check), db: Session = Depends(get_db)):
    doc: Doc = access["doc"]

    if access["is_owner"]:
        relations = get_document_user_relations(doc_id=doc_id, db=db)
        return document_owner_DTO(doc=doc, relations=relations)

    return document_manager_DTO(doc=doc, access_type=access["access_type"])


@router.get("/{doc_id}/status")
def retrieve_document_processing_status(
    doc_id: UUID,
    access=Depends(owner_or_relation_document_check),
    db: Session = Depends(get_db),
):
    return get_document_extraction_status(doc_id=doc_id, access=access, db=db)


@router.delete("/delete/{doc_id}", dependencies=[Depends(id_owner_document_check)])
def delete_document(doc_id: UUID, db: Session = Depends(get_db)):
    doc_deleted = delete_doc(doc_id=doc_id, db=db)
    return {
        "message": f"Documento {doc_id} deletado com sucesso.",
        "deleted_document_titulo": doc_deleted.title,
        "deleted_document_description": doc_deleted.description
    }


@router.patch("/update/{doc_id}", dependencies=[Depends(id_owner_document_check)])
def patch_document(doc_id: UUID, doc_atualizar: Document_Update, db: Session = Depends(get_db)):
    doc_updated: Doc = patch_doc(doc_id=doc_id, doc_atualizar=doc_atualizar, db=db)
    relations = get_document_user_relations(doc_id=doc_id, db=db)

    return {
        'message': "Documento atualizado!",
        'title': doc_updated.title,
        'status': doc_updated.status,
        'description': doc_updated.description,
        'error_message': doc_updated.error_message,
        'admin_code': doc_updated.document_permission.admin_code,
        'view_code': doc_updated.document_permission.view_code,
        'permissao_visualizacao_tipo': doc_updated.document_permission.permission_type,
        'permissao_admin_users': [relation.user_id for relation in relations if relation.relation_type == "gerente"],
        'permissao_visualizacao_users': [relation.user_id for relation in relations if relation.relation_type == "visualizador"],
    }