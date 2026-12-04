from pydantic import BaseModel, Field


class Evaluation_Content(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=300)
    found_answer: bool | None = None
