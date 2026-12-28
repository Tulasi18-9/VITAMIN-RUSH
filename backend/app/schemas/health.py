from typing import Literal

from pydantic import BaseModel


class HealthRead(BaseModel):
    status: Literal["ok"] = "ok"
    version: str


class ReadinessRead(BaseModel):
    status: Literal["ready", "unavailable"]
    database: Literal["connected", "unreachable"]
    schema_revision: str | None
