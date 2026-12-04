import unicodedata


# Prefixos normalizados (sem acento e em minúsculas) usados para detectar
# quando a IA apenas informou que o conteúdo não está no documento. A checagem
# é por prefixo para não marcar como "sem resposta" uma resposta parcial que
# cite, no meio do texto, algo que não foi encontrado.
NOT_FOUND_PREFIXES = (
    "nao encontrei essa informacao",
    "nao encontrei a informacao",
    "nao encontrei essa resposta",
    "nao encontrei no documento",
    "nao consta no documento",
    "nao ha essa informacao",
    "nao foi possivel encontrar",
    "nao consegui encontrar",
)

NOT_FOUND_FULL_MARKER = "nao encontrei essa informacao no documento"


def normalize_for_match(text: str | None) -> str:
    if not text:
        return ""

    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(without_accents.lower().split())


def is_not_found_answer(text: str | None) -> bool:
    normalized = normalize_for_match(text)

    if not normalized:
        return False

    if NOT_FOUND_FULL_MARKER in normalized:
        return True

    return normalized.startswith(NOT_FOUND_PREFIXES)
