from __future__ import annotations


class AIError(Exception):
    """Erro de IA com mensagem segura para o cliente e detalhe interno.

    ``detail`` é o texto devolvido ao usuário. ``reason`` guarda o motivo
    técnico (provider, status, exceção) e só deve ser usado em logs.
    """

    code = "ai_error"
    status_code = 502
    retryable = True
    default_detail = "Não foi possível processar a resposta da IA. Tente novamente."

    def __init__(
        self,
        detail: str | None = None,
        *,
        reason: str | None = None,
        retry_after: int | None = None,
    ) -> None:
        self.detail = detail or self.default_detail
        self.reason = reason or self.detail
        self.retry_after = retry_after
        super().__init__(self.reason)


class AINotConfiguredError(AIError):
    code = "ai_not_configured"
    status_code = 503
    retryable = False
    default_detail = "O serviço de IA não está configurado. Avise o administrador."


class AIUnavailableError(AIError):
    code = "ai_unavailable"
    status_code = 503
    retryable = True
    default_detail = "O serviço de IA está indisponível no momento. Tente novamente em instantes."


class AIRateLimitError(AIError):
    code = "ai_rate_limited"
    status_code = 429
    retryable = True
    default_detail = "Muitas solicitações à IA em pouco tempo. Aguarde alguns segundos e tente novamente."


class AITimeoutError(AIError):
    code = "ai_timeout"
    status_code = 504
    retryable = True
    default_detail = "A IA demorou demais para responder. Tente novamente."


class AIAuthError(AIError):
    code = "ai_auth_error"
    status_code = 503
    retryable = False
    default_detail = "O serviço de IA recusou a autenticação. Avise o administrador."


class AIInvalidResponseError(AIError):
    code = "ai_invalid_response"
    status_code = 502
    retryable = True
    default_detail = "A IA não retornou uma resposta válida. Tente novamente."
