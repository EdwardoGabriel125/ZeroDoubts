from pydantic import BaseModel, Field
from uuid import UUID

class Login(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=100)

class Register(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=100)

class Delete(BaseModel):
    id: UUID

class Update(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    email: str | None = Field(default=None, min_length=5, max_length=254)
    password: str | None = Field(default=None, min_length=8, max_length=100)