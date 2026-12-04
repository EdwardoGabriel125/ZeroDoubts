from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.database import get_db
from middlewares.auth_middleware import get_current_user
from models_view.auth_model_view import User
from schemas.evaluation_schema import Evaluation_Content
from services.panel_service import evaluate_message

router = APIRouter(
    prefix="/evaluation",
    tags=["Avaliação"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/{message_id}")
def create_evaluation_route(
    message_id: UUID,
    evaluation: Evaluation_Content,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return evaluate_message(message_id=message_id, user_id=user.id, evaluation=evaluation, db=db)
