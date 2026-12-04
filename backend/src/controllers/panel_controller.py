from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from config.database import get_db
from middlewares.auth_middleware import get_current_user
from middlewares.doc_middleware import panel_access_check, panel_owner_check
from schemas.panel_schema import (
    AIConfig_Content,
    AIConfig_Update,
    Glossary_Content,
    RagRebuild_Content,
)
from services.panel_service import (
    add_glossary_term,
    generate_suggestions,
    get_ai_configuration,
    get_panel,
    get_panel_question,
    list_glossary,
    patch_ai_configuration,
    rebuild_rag,
    save_ai_configuration,
)

router = APIRouter(
    prefix="/panel",
    tags=["Painel"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/{doc_id}")
def retrieve_panel(doc_id: UUID, access=Depends(panel_access_check), db: Session = Depends(get_db)):
    return get_panel(doc_id=doc_id, access=access, db=db)


@router.get("/{doc_id}/questions/{question_id}")
def retrieve_panel_question(
    doc_id: UUID,
    question_id: UUID,
    access=Depends(panel_access_check),
    db: Session = Depends(get_db),
):
    return get_panel_question(doc_id=doc_id, question_id=question_id, db=db)


@router.get("/{doc_id}/ai-config")
def retrieve_ai_config(doc_id: UUID, access=Depends(panel_access_check), db: Session = Depends(get_db)):
    return get_ai_configuration(doc_id=doc_id, access=access, db=db)


@router.post("/{doc_id}/ai-config")
def create_ai_config(doc_id: UUID, ai_config: AIConfig_Content, access=Depends(panel_owner_check), db: Session = Depends(get_db)):
    return save_ai_configuration(doc_id=doc_id, ai_config_content=ai_config, db=db)


@router.patch("/{doc_id}/ai-config")
def update_ai_config_route(doc_id: UUID, ai_config: AIConfig_Update, access=Depends(panel_owner_check), db: Session = Depends(get_db)):
    return patch_ai_configuration(doc_id=doc_id, ai_config_update=ai_config, db=db)


@router.patch("/{doc_id}/rag/rebuild")
def republish_rag(
    doc_id: UUID,
    rag_rebuild: RagRebuild_Content,
    background_tasks: BackgroundTasks,
    access=Depends(panel_owner_check),
    db: Session = Depends(get_db),
):
    return rebuild_rag(
        doc_id=doc_id,
        apply_glossary=rag_rebuild.apply_glossary,
        background_tasks=background_tasks,
        db=db,
    )


@router.get("/{doc_id}/glossary")
def retrieve_glossary(doc_id: UUID, access=Depends(panel_access_check), db: Session = Depends(get_db)):
    return list_glossary(doc_id=doc_id, db=db)


@router.post("/{doc_id}/glossary")
def create_glossary(doc_id: UUID, glossary: Glossary_Content, access=Depends(panel_owner_check), db: Session = Depends(get_db)):
    return add_glossary_term(doc_id=doc_id, glossary=glossary, db=db)


@router.post("/{doc_id}/suggestions")
def retrieve_ai_suggestions(doc_id: UUID, access=Depends(panel_owner_check), db: Session = Depends(get_db)):
    return generate_suggestions(doc_id=doc_id, db=db)
