from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class WorkflowStep(BaseModel):
    action: Literal["create_task", "update_task_status"]
    title: str | None = Field(default=None, max_length=200)
    description: str = Field(default="", max_length=10_000)
    employee_id: str | None = None
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    task_id: str | None = None
    status: str | None = Field(default=None, pattern="^(pending|in_progress|completed|failed|cancelled)$")

    @model_validator(mode="after")
    def validate_action_fields(self):
        if self.action == "create_task" and not self.title:
            raise ValueError("create_task steps require a title")
        if self.action == "update_task_status" and (not self.task_id or not self.status):
            raise ValueError("update_task_status steps require task_id and status")
        return self


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=2_000)
    steps: list[WorkflowStep] = Field(min_length=1, max_length=20)


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2_000)
    status: str | None = Field(default=None, pattern="^(enabled|paused)$")
    steps: list[WorkflowStep] | None = Field(default=None, min_length=1, max_length=20)


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    steps: list[dict]
    status: str
    created_at: datetime


class WorkflowRunRead(BaseModel):
    id: str
    workflow_id: str
    status: str
    output: dict
    error: str | None
    started_at: datetime
    finished_at: datetime | None
