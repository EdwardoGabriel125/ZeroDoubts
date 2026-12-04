from pydantic import BaseModel, Field, ConfigDict


class Chat_Content(BaseModel):
    user_content: str = Field(min_length=1, max_length=500)

class Chat_Content_AI(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ai_response: str
    encontrou_resposta: bool
    page_from_doc: list[int]

class Chat_Normalize_AI(BaseModel):
    model_config = ConfigDict(extra="forbid")
    normalized_question : str