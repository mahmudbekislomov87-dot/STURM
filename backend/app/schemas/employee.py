from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EmployeeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    role: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=2_000)
    instructions: str = Field(default="", max_length=12_000)
    requires_approval: bool = False
    provider_name: str | None = Field(default=None, max_length=100)
    model_name: str | None = Field(default=None, max_length=120)


class EmployeeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    role: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=2_000)
    instructions: str | None = Field(default=None, max_length=12_000)
    status: str | None = Field(default=None, pattern="^(active|paused)$")
    requires_approval: bool | None = None
    provider_name: str | None = Field(default=None, max_length=100)
    model_name: str | None = Field(default=None, max_length=120)


class EmployeeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    role: str
    description: str
    instructions: str
    status: str
    requires_approval: bool
    provider_name: str | None
    model_name: str | None
    created_at: datetime
