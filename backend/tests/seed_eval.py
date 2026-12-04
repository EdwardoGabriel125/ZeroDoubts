"""Cria uma conversa e uma resposta da IA diretamente no banco.

Útil para testar a avaliação (História 6) sem depender da Groq.

Uso (dentro do container backend):
    python tests/seed_eval.py <document_id> <user_email>

Imprime o message_id criado.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config.database import SessionLocal
from models.auth_model import get_user_by_email
from models_view.auth_model_view import User  # noqa: F401
from models_view.chat_model_view import Conversation, Message
from models_view.doc_model_view import Doc, Doc_chunk, Doc_permission, Document_User_Relations  # noqa: F401
from models_view.panel_model_view import (  # noqa: F401
    DocumentAIConfig,
    DocumentEvaluation,
    DocumentPanel,
    GlossaryTerm,
    PanelFrequentQuestion,
    PanelPublication,
)


def main() -> int:
    if len(sys.argv) != 3:
        print("uso: python tests/seed_eval.py <document_id> <user_email>")
        return 2

    doc_id, email = sys.argv[1], sys.argv[2]
    db = SessionLocal()
    try:
        doc = db.get(Doc, doc_id)
        if not doc:
            print(f"documento não encontrado: {doc_id}")
            return 1

        user = get_user_by_email(email=email, db=db)
        if not user:
            print(f"usuário não encontrado: {email}")
            return 1

        conversation = Conversation(document_id=doc.id, user_id=user.id, title="seed avaliação")
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content="Resposta simulada da IA para teste de avaliação.",
            page_from_doc=[1],
            answered=True,
        )
        db.add(message)
        db.commit()
        db.refresh(message)

        print(message.id)
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
