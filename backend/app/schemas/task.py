from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=10_000)
    employee_id: str | None = None
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")


class TaskUpdate(BaseModel):
    employee_id: str | None = None
    status: str | None = Field(default=None, pattern="^(pending|in_progress|awaiting_approval|completed|failed|cancelled)$")
    priority: str | None = Field(default=None, pattern="^(low|normal|high|urgent)$")


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str | None
    title: str
    description: str
    status: str
    priority: str
    result: str | None
    error: str | None
    created_at: datetime
    updated_at: datetime
