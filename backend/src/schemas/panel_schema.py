from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


AITone = Literal["formal", "coloquial", "meio_termo", "personalizado"]


class RagRebuild_Content(BaseModel):
    apply_glossary: bool = True


class Glossary_Content(BaseModel):
    term: str = Field(min_length=1, max_length=200)
    definition: str | None = Field(default=None, max_length=500)


class PanelSuggestion_AI_Item(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titulo: str
    descricao: str
    tipo: Literal["documentacao", "glossario", "rag"]
    prioridade: Literal["alta", "media", "baixa"]


class PanelSuggestion_AI(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resumo: str
    sugestoes: list[PanelSuggestion_AI_Item]


class AIConfig_Content(BaseModel):
    tone: AITone = "formal"
    custom_tone_prompt: str | None = Field(default=None, max_length=1000)
    business_context: str | None = Field(default=None, max_length=2000)


class AIConfig_Update(BaseModel):
    tone: AITone | None = None
    custom_tone_prompt: str | None = Field(default=None, max_length=1000)
    business_context: str | None = Field(default=None, max_length=2000)
