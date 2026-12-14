from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ai_gateway import (
    GatewayError,
    chat_completion,
    public_provider_list,
)

router = APIRouter()


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=20_000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    provider: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=120)
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=800, ge=1, le=8_000)


@router.get("/providers")
async def list_providers() -> dict:
    return {"providers": public_provider_list()}


@router.post("/chat")
async def create_chat_completion(payload: ChatRequest) -> dict:
    try:
        return await chat_completion(
            messages=[message.model_dump() for message in payload.messages],
            provider_name=payload.provider,
            model_name=payload.model,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
        )
    except GatewayError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
