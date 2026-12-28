import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import CleanText


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: uuid.UUID | None = None
    message: Annotated[CleanText, Field(min_length=1, max_length=500)]


class Link(BaseModel):
    label: str
    path: str


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: Literal["user", "assistant"]
    text: str
    source: Literal["rules", "ollama"] | None
    links: list[Link]


class ChatReply(BaseModel):
    session_id: uuid.UUID
    question: MessageRead
    answer: MessageRead


class SessionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    updated_at: datetime


class SessionRead(SessionSummary):
    messages: list[MessageRead]
