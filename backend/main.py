import logging
import os
import sys
import uuid
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from config.database import Base, engine
from utils.ai_errors import AIError

from controllers.auth_controller import router as auth_router
from controllers.chat_controller import router as chat_router
from controllers.doc_controller import router as doc_router
from controllers.evaluation_controller import router as evaluation_router
from controllers.panel_controller import router as panel_router

from models_view.auth_model_view import User  # Importa os models para o SQLAlchemy registrá-los
from models_view.chat_model_view import Conversation, Message
from models_view.doc_model_view import (
    Doc,
    Doc_chunk,
    Doc_permission,
    Document_User_Relations,
    DocumentProcessingJob,
)
from models_view.panel_model_view import (
    DocumentAIConfig,
    DocumentEvaluation,
    DocumentPanel,
    GlossaryTerm,
    PanelFrequentQuestion,
)

try:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
except Exception:
    pass

Base.metadata.create_all(bind=engine)

logger = logging.getLogger("zerodoubts")

app = FastAPI(title="ZeroDoubts")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _request_id(request: Request) -> str:
    return (
        getattr(request.state, "request_id", None)
        or request.headers.get("x-request-id")
        or uuid.uuid4().hex
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": jsonable_encoder(exc.errors()),
            "message": "Dados inválidos na requisição.",
            "code": "validation_error",
            "request_id": _request_id(request),
            "retryable": False,
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    detail = jsonable_encoder(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": detail,
            "message": detail,
            "code": "http_error",
            "request_id": _request_id(request),
            "retryable": exc.status_code >= 500,
        },
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(AIError)
async def ai_exception_handler(request: Request, exc: AIError):
    request_id = _request_id(request)

    # O motivo técnico fica só no log; o cliente recebe uma mensagem segura.
    logger.warning(
        "Erro de IA em %s %s. code=%s retryable=%s request_id=%s motivo=%s",
        request.method,
        request.url.path,
        exc.code,
        exc.retryable,
        request_id,
        exc.reason,
    )

    headers = {}
    if exc.retry_after is not None:
        headers["Retry-After"] = str(exc.retry_after)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "message": exc.detail,
            "code": exc.code,
            "request_id": request_id,
            "retryable": exc.retryable,
        },
        headers=headers or None,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = _request_id(request)
    logger.exception(
        "Erro não tratado em %s %s. request_id=%s",
        request.method,
        request.url.path,
        request_id,
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Erro interno do servidor.",
            "message": "Erro interno do servidor.",
            "code": "internal_error",
            "request_id": request_id,
            "retryable": True,
        },
    )


app.include_router(auth_router)
app.include_router(doc_router)
app.include_router(chat_router)
app.include_router(panel_router)
app.include_router(evaluation_router)

@app.get("/health")
def health():
    return {"status" : "check"}