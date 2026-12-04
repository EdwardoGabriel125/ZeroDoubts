from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
from uuid import UUID

class Document_Content(BaseModel):
    title: str
    description: str
    admin_permission_users: list[UUID] | None = None
    view_permission_users: list[UUID] | None = None
    # Todo documento exige código de acesso. O tipo público foi removido.
    permission_type: Literal['only_chosen'] = 'only_chosen'


class Document_Update(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    description: str | None = Field(default=None, min_length=1)
    admin_permission_users: list[UUID] | None = None
    view_permission_users: list[UUID] | None = None
    permission_type: Literal['only_chosen'] | None = None


class Join_Document(BaseModel):
    code: int = Field(ge=10_000_000, le=99_999_999)

#class Response_Document_Content(BaseModel):
#    model_config = ConfigDict(from_attributes=True)
#    title: str
#    status: str
#    description: str
#    admin_code: str | None = None
#    view_code: str | None = None
#    admin_permission_users: str | None = None
#    view_permission_users: str | None = None