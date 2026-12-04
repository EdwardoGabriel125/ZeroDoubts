import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID
import secrets

import pdfplumber
import pypdfium2 as pdfium
import pytesseract
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config.database import SessionLocal
from config.limits import MAX_PDF_PAGES
from dto.document_DTO import document_manager_DTO
from models.auth_model import get_users_by_ids
from models.doc_model import (
    delete_document_chunks,
    get_document,
    get_or_create_processing_job,
    get_processing_job,
    save_document_chunks,
    save_document_processing_failed,
    get_all_documents_from_owner,
    get_document_chunk_stats,
    get_document_user_relations,
    get_documents_shared_with_user,
    get_user_relation_with_document,
    delete_doc_from_owner,
    patch_doc_of_owner,
    save_document_user_relation,
    save_relations,
    salvar_permissoes_document,
    get_permission_by_admin_code,
    get_permission_by_view_code,
    delete_doc_user_relations_of_owner,
    update_processing_job,
)
from models.panel_model import get_glossary_terms, update_panel_rebuild_status
from models_view.doc_model_view import Doc, Doc_chunk
from schemas.doc_schema import Document_Content, Document_Update

from models_view.doc_model_view import Document_User_Relations

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL") or "sentence-transformers/all-mpnet-base-v2"
_embed_model: Any | None = None

# Atualiza o progresso no banco em intervalos para não transformar cada página
# ou chunk em um commit. O frontend consulta o status a cada 5s.
PROGRESS_PAGE_INTERVAL = 10
EMBED_BATCH_SIZE = 64

EXTRACT_PROGRESS_START = 5
EXTRACT_PROGRESS_END = 50
CHUNK_PROGRESS_END = 55
EMBEDDING_PROGRESS_END = 95


def get_embed_model() -> Any:
    global _embed_model
    if _embed_model is None:
        from sentence_transformers import SentenceTransformer

        _embed_model = SentenceTransformer(EMBEDDING_MODEL)
    return _embed_model


def count_pdf_pages_from_bytes(data: bytes) -> int:
    pdf = pdfium.PdfDocument(data)
    try:
        return len(pdf)
    finally:
        pdf.close()


def count_pdf_pages_from_path(pdf_path: str | Path) -> int:
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        return len(pdf)
    finally:
        pdf.close()


def iter_pdf_pages(pdf_path: str, min_text_length: int = 20):
    """Itera as páginas entregando (página, total, texto, usou_ocr)."""
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)

        for page_num, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            used_ocr = False

            if len(text) < min_text_length:
                image = page.to_image(resolution=200).original
                ocr_text = pytesseract.image_to_string(image, lang="por+eng").strip()
                if len(ocr_text) > len(text):
                    text = ocr_text
                    used_ocr = True

            yield page_num, total_pages, text, used_ocr


def extract_pages(pdf_path: str, min_text_length: int = 20) -> list[tuple[int, str]]:
    return [
        (page_num, text)
        for page_num, _, text, _ in iter_pdf_pages(pdf_path, min_text_length=min_text_length)
        if text
    ]


def split_into_chunks(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size deve ser maior que overlap.")

    chunks: list[str] = []
    step = chunk_size - overlap
    for start in range(0, len(text), step):
        piece = text[start : start + chunk_size].strip()
        if piece:
            chunks.append(piece)
    return chunks


def build_document_chunks(doc_id: UUID | str, pages: list[tuple[int, str]]) -> list[dict]:
    chunk_records: list[dict] = []

    for page_num, page_text in pages:
        for idx, piece in enumerate(split_into_chunks(page_text)):
            chunk_records.append(
                {
                    "document_id": doc_id,
                    "page_number": page_num,
                    "chunk_index": idx,
                    "content": piece,
                }
            )

    return chunk_records


def apply_glossary_to_pages(pages: list[tuple[int, str]], glossary: list) -> list[tuple[int, str]]:
    processed_pages: list[tuple[int, str]] = []

    for page_num, page_text in pages:
        for term in glossary:
            if term.definition:
                page_text = page_text.replace(term.term, term.definition)
        processed_pages.append((page_num, page_text))

    return processed_pages


def process_document(
    doc_id: UUID | str,
    file_path: str,
    apply_glossary: bool = False,
    replace_chunks: bool = False,
    is_rebuild: bool = False,
) -> str:
    db: Session = SessionLocal()

    try:
        doc = get_document(doc_id=doc_id, db=db)
        if not doc:
            return "not_found"

        doc.status = "processando"
        doc.error_message = None
        db.commit()

        update_panel_rebuild_status(
            document_id=doc_id,
            status="processando",
            db=db,
            is_rebuild=is_rebuild,
        )
        job = get_or_create_processing_job(doc_id=doc_id, db=db, is_rebuild=is_rebuild)
        update_processing_job(job=job, db=db, stage="extraindo", message="Lendo o PDF...")

        pages: list[tuple[int, str]] = []
        total_pages = 0
        ocr_pages = 0

        for page_num, page_total, text, used_ocr in iter_pdf_pages(str(Path(file_path))):
            total_pages = page_total

            if total_pages > MAX_PDF_PAGES:
                raise ValueError(
                    f"PDF com {total_pages} páginas excede o limite de {MAX_PDF_PAGES} páginas."
                )

            if text:
                pages.append((page_num, text))

            if used_ocr:
                ocr_pages += 1

            if page_num == 1:
                update_processing_job(
                    job=job,
                    db=db,
                    total_pages=total_pages,
                    message=f"Extraindo texto de {total_pages} páginas...",
                )

            if page_num % PROGRESS_PAGE_INTERVAL == 0 or page_num == total_pages:
                progress = EXTRACT_PROGRESS_START + (
                    (page_num / total_pages) * (EXTRACT_PROGRESS_END - EXTRACT_PROGRESS_START)
                )
                update_processing_job(
                    job=job,
                    db=db,
                    processed_pages=page_num,
                    ocr_pages=ocr_pages,
                    progress_percent=round(progress, 1),
                    message=f"Extraindo texto: página {page_num} de {total_pages}.",
                )

        if not pages:
            raise ValueError("Não foi possível extrair texto do PDF.")

        if apply_glossary:
            glossary = get_glossary_terms(document_id=doc_id, db=db)
            pages = apply_glossary_to_pages(pages=pages, glossary=glossary)

        update_processing_job(
            job=job,
            db=db,
            stage="dividindo",
            progress_percent=EXTRACT_PROGRESS_END,
            message="Dividindo o texto em chunks...",
            processed_pages=total_pages,
            ocr_pages=ocr_pages,
        )

        chunk_records = build_document_chunks(doc_id=doc_id, pages=pages)
        total_chunks = len(chunk_records)

        if not total_chunks:
            raise ValueError("Não foi possível extrair texto do PDF.")

        update_processing_job(
            job=job,
            db=db,
            stage="gerando_embeddings",
            total_chunks=total_chunks,
            progress_percent=CHUNK_PROGRESS_END,
            message=f"{total_chunks} chunks gerados. Gerando embeddings...",
        )

        texts_to_encode = [f"passage: {item['content']}" for item in chunk_records]
        vectors = []

        for start in range(0, total_chunks, EMBED_BATCH_SIZE):
            batch = texts_to_encode[start : start + EMBED_BATCH_SIZE]
            vectors.extend(get_embed_model().encode(batch, normalize_embeddings=True))
            processed_chunks = min(start + len(batch), total_chunks)
            progress = CHUNK_PROGRESS_END + (
                (processed_chunks / total_chunks) * (EMBEDDING_PROGRESS_END - CHUNK_PROGRESS_END)
            )
            update_processing_job(
                job=job,
                db=db,
                processed_chunks=processed_chunks,
                progress_percent=round(progress, 1),
                message=f"Gerando embeddings: {processed_chunks} de {total_chunks} chunks.",
            )

        update_processing_job(
            job=job,
            db=db,
            stage="salvando",
            progress_percent=EMBEDDING_PROGRESS_END,
            message="Salvando chunks no banco...",
        )

        db_chunks = [
            Doc_chunk(
                document_id=item["document_id"],
                page_number=item["page_number"],
                chunk_index=item["chunk_index"],
                chunk_text=item["content"],
                embedding=vectors[i].tolist(),
            )
            for i, item in enumerate(chunk_records)
        ]

        doc = get_document(doc_id=doc_id, db=db)
        if not doc:
            raise ValueError("Documento removido durante o processamento.")

        if replace_chunks:
            delete_document_chunks(document_id=doc.id, db=db, commit=False)

        save_document_chunks(doc=doc, chunks=db_chunks, db=db)
        update_panel_rebuild_status(
            document_id=doc_id,
            status="concluido",
            db=db,
            is_rebuild=is_rebuild,
        )
        update_processing_job(
            job=job,
            db=db,
            status="concluido",
            stage="concluido",
            progress_percent=100.0,
            processed_pages=total_pages,
            ocr_pages=ocr_pages,
            processed_chunks=total_chunks,
            message="Processamento concluído.",
            finished_at=datetime.now(timezone.utc),
        )
        return "concluido"

    except Exception as exc:
        db.rollback()
        doc = get_document(doc_id=doc_id, db=db)
        if doc:
            save_document_processing_failed(doc=doc, exc=exc, db=db)
            update_panel_rebuild_status(
                document_id=doc.id,
                status="falhou",
                db=db,
                is_rebuild=is_rebuild,
            )
            job = get_processing_job(doc_id=doc.id, db=db)
            if job:
                update_processing_job(
                    job=job,
                    db=db,
                    status="falhou",
                    stage="falhou",
                    message=str(exc)[:500],
                    finished_at=datetime.now(timezone.utc),
                )
        return "falhou"

    finally:
        db.close()


def enqueue_document_processing(doc_id: UUID | str, file_path: str, background_tasks: BackgroundTasks) -> None:
    background_tasks.add_task(process_document, doc_id, file_path)

def validate_permission_users(id_owner: UUID, admin_users: list[UUID] | None, view_users: list[UUID] | None, db: Session):
    requested_users = set(admin_users or []) | set(view_users or [])

    if not requested_users:
        return

    if id_owner in requested_users:
        raise HTTPException(
            status_code=400,
            detail="O dono do documento não deve ser informado nas listas de permissão.",
        )

    found_users = {user.id for user in get_users_by_ids(ids=list(requested_users), db=db)}
    missing_users = requested_users - found_users

    if missing_users:
        missing = ", ".join(str(user_id) for user_id in sorted(missing_users, key=str))
        raise HTTPException(status_code=400, detail=f"Usuários não encontrados: {missing}")


def save_user_doc_relations(doc_id: UUID, admin_users: list[UUID] | None, view_users: list[UUID] | None, db: Session):
    relations_by_user: dict[UUID, str] = {}

    for user_id_admin in admin_users or []:
        relations_by_user[user_id_admin] = "gerente"

    for user_id_viewer in view_users or []:
        relations_by_user.setdefault(user_id_viewer, "visualizador")

    doc_relation_users = [
        Document_User_Relations(
            document_id=doc_id,
            user_id=user_id,
            relation_type=relation_type,
        )
        for user_id, relation_type in relations_by_user.items()
    ]

    if not doc_relation_users:
        return "Nenhum usuário colocado na relação."

    return save_relations(doc_relation_users=doc_relation_users, db=db)

def gerar_codigo_8_digitos() -> int:
    # Gera um inteiro seguro entre 10.000.000 e 99.999.999 (sempre 8 dígitos)
    return secrets.randbelow(90_000_000) + 10_000_000

def save_doc_permissions(id_document: UUID, id_owner: UUID, doc_config: Document_Content, db: Session):
    for _ in range(5):
        adm_code = gerar_codigo_8_digitos()
        while get_permission_by_admin_code(admin_code=adm_code, db=db):
            adm_code = gerar_codigo_8_digitos()

        vw_code = gerar_codigo_8_digitos()
        while get_permission_by_view_code(view_code=vw_code, db=db):
            vw_code = gerar_codigo_8_digitos()

        try:
            result = salvar_permissoes_document(
                id_document=id_document,
                owner_id=id_owner,
                doc_config=doc_config,
                db=db,
                admin_code=adm_code,
                view_code=vw_code,
            )

            if not result:
                raise HTTPException(status_code=500, detail="Ocorreu um erro ao salvar o documento.")

            return result
        except IntegrityError:
            db.rollback()

    raise HTTPException(status_code=500, detail="Não foi possível gerar códigos únicos para o documento.")


def join_document_by_code(code: int, user_id: UUID, db: Session):
    permission = get_permission_by_admin_code(admin_code=code, db=db)
    relation_type = "gerente"

    if not permission:
        permission = get_permission_by_view_code(view_code=code, db=db)
        relation_type = "visualizador"

    if not permission:
        raise HTTPException(status_code=404, detail="Código inválido.")

    if permission.owner_id == user_id:
        return {
            "message": "Você já é o dono deste documento.",
            "document_id": permission.doc_id,
            "relation_type": "owner",
        }

    existing_relation = get_user_relation_with_document(
        doc_id=permission.doc_id,
        user_id=user_id,
        db=db,
    )

    if existing_relation:
        if relation_type == "gerente" and existing_relation.relation_type != "gerente":
            existing_relation.relation_type = "gerente"
            db.commit()
            return {
                "message": "Seu acesso foi atualizado para gerente.",
                "document_id": permission.doc_id,
                "relation_type": "gerente",
            }

        return {
            "message": "Você já tem acesso a este documento.",
            "document_id": permission.doc_id,
            "relation_type": existing_relation.relation_type,
        }

    save_document_user_relation(
        doc_id=permission.doc_id,
        user_id=user_id,
        relation_type=relation_type,
        db=db,
    )

    return {
        "message": "Acesso concedido ao documento.",
        "document_id": permission.doc_id,
        "relation_type": relation_type,
    }


def get_shared_documents(id_user: UUID, db: Session):
    rows = get_documents_shared_with_user(user_id=id_user, db=db)

    return [
        document_manager_DTO(doc=doc, access_type=relation_type)
        for doc, relation_type in rows
    ]


def get_document_extraction_status(doc_id: UUID, access: dict, db: Session):
    doc: Doc | None = get_document(doc_id=doc_id, db=db)

    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    chunks_count, pages_with_text, last_page, total_characters = get_document_chunk_stats(
        doc_id=doc_id,
        db=db,
    )
    job = get_processing_job(doc_id=doc_id, db=db)

    total_pages = (job.total_pages if job and job.total_pages else last_page) or 0
    page_coverage = round(pages_with_text / total_pages, 4) if total_pages else 0.0
    average_characters_per_page = round(total_characters / pages_with_text, 2) if pages_with_text else 0.0

    if doc.status == "falhou":
        extraction_quality = "falhou"
    elif doc.status != "concluido":
        extraction_quality = "pendente"
    elif page_coverage >= 0.9 and average_characters_per_page >= 500:
        extraction_quality = "boa"
    elif page_coverage >= 0.6:
        extraction_quality = "parcial"
    else:
        extraction_quality = "baixa"

    if job:
        processing = {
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
    else:
        processing = {
            "status": doc.status,
            "stage": "concluido" if doc.status == "concluido" else "falhou" if doc.status == "falhou" else "iniciando",
            "message": None,
            "progress_percent": 100.0 if doc.status == "concluido" else 0.0,
            "processed_pages": pages_with_text,
            "total_pages": total_pages,
            "processed_chunks": chunks_count,
            "total_chunks": chunks_count,
            "ocr_pages": 0,
            "is_rebuild": False,
            "started_at": None,
            "updated_at": None,
            "finished_at": None,
        }

    result = {
        "document_id": doc.id,
        "status": doc.status,
        "extraction_quality": extraction_quality,
        "page_coverage": page_coverage,
        "pages_with_text": pages_with_text,
        "total_pages": total_pages,
        "chunks_count": chunks_count,
        "total_characters": total_characters,
        "average_characters_per_page": average_characters_per_page,
        "processing": processing,
    }

    if access["is_owner"]:
        result["error_message"] = doc.error_message

    return result


def get_pdf_status(doc_id: UUID, db: Session):
    doc: Doc | None = get_document(doc_id=doc_id, db=db)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")
    return doc


def get_all_documents(id_user: UUID, db: Session):
    docs = get_all_documents_from_owner(id_user=id_user, db=db)
    return docs


def delete_doc(doc_id: UUID, db: Session):
    doc: Doc | None = get_document(doc_id=doc_id, db=db)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado.")

    file_path = Path(doc.file_path) if doc.file_path else None
    deleted_doc = delete_doc_from_owner(doc=doc, db=db)

    if file_path:
        try:
            if file_path.exists() and file_path.is_file():
                file_path.unlink()
        except OSError:
            # O registro já foi removido; falha ao apagar o arquivo não deve
            # quebrar a resposta para o usuário.
            logging.getLogger("zerodoubts.docs").warning(
                "Não foi possível remover o arquivo do documento %s: %s",
                doc_id,
                file_path,
                exc_info=True,
            )

    return deleted_doc


def patch_doc(doc_id: UUID, doc_atualizar: Document_Update, db: Session):
    existing_doc: Doc | None = get_document(doc_id=doc_id, db=db)

    if not existing_doc:
        raise HTTPException(status_code=404, detail="Documento não encontrado para atualizar.")

    admin_users = doc_atualizar.admin_permission_users
    view_users = doc_atualizar.view_permission_users
    relations_changed = admin_users is not None or view_users is not None

    # PATCH é parcial: quando só uma das listas é enviada, preserva a outra.
    if relations_changed:
        existing_relations = get_document_user_relations(doc_id=doc_id, db=db)

        if admin_users is None:
            admin_users = [relation.user_id for relation in existing_relations if relation.relation_type == "gerente"]

        if view_users is None:
            view_users = [relation.user_id for relation in existing_relations if relation.relation_type == "visualizador"]

    validate_permission_users(
        id_owner=existing_doc.document_permission.owner_id,
        admin_users=admin_users,
        view_users=view_users,
        db=db,
    )

    doc_updated = patch_doc_of_owner(doc_id=doc_id, doc_atualizar=doc_atualizar, db=db)

    if relations_changed:
        delete_doc_user_relations_of_owner(doc_id=doc_id, db=db)
        save_user_doc_relations(
            doc_id=doc_id,
            admin_users=admin_users,
            view_users=view_users,
            db=db,
        )

    return doc_updated