from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ProviderCredential, Workspace
from app.db.session import get_db
from app.schemas.provider import ProviderCreate, ProviderRead, ProviderUpdate
from app.services.ai_gateway import GatewayError, chat_completion, public_provider_list
from app.core.security import encrypt_secret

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


def default_workspace(db: Session) -> Workspace:
    workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not initialized")
    return workspace


def find_provider(db: Session, workspace: Workspace, provider_id: str) -> ProviderCredential:
    provider = db.scalar(
        select(ProviderCredential).where(
            ProviderCredential.id == provider_id,
            ProviderCredential.workspace_id == workspace.id,
        )
    )
    if provider is None:
        raise HTTPException(status_code=404, detail="Provider not found")
    return provider


@router.get("/providers")
async def list_providers(db: Session = Depends(get_db)) -> dict:
    return {"providers": public_provider_list(db)}


@router.post("/providers", response_model=ProviderRead, status_code=status.HTTP_201_CREATED)
async def add_provider(payload: ProviderCreate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Provider name cannot be blank")
    if payload.is_default and not payload.enabled:
        raise HTTPException(status_code=422, detail="A disabled provider cannot be the default")
    if any(item["name"].lower() == name.lower() for item in public_provider_list(db)):
        raise HTTPException(status_code=409, detail="A provider with this name already exists")

    existing_providers = public_provider_list(db)
    has_enabled_default = any(item["enabled"] and item["is_default"] for item in existing_providers)
    should_be_default = payload.is_default or (payload.enabled and not has_enabled_default)
    if should_be_default:
        db.query(ProviderCredential).filter(
            ProviderCredential.workspace_id == workspace.id
        ).update({ProviderCredential.is_default: False})

    provider = ProviderCredential(
        workspace_id=workspace.id,
        name=name,
        base_url=str(payload.base_url).rstrip("/"),
        api_key_encrypted=encrypt_secret(payload.api_key),
        model=payload.model,
        enabled=payload.enabled,
        is_default=should_be_default,
    )
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return provider


@router.patch("/providers/{provider_id}", response_model=ProviderRead)
async def update_provider(
    provider_id: str,
    payload: ProviderUpdate,
    db: Session = Depends(get_db),
):
    workspace = default_workspace(db)
    provider = find_provider(db, workspace, provider_id)
    changes = payload.model_dump(exclude_unset=True)
    if "api_key" in changes and changes["api_key"]:
        provider.api_key_encrypted = encrypt_secret(changes.pop("api_key"))
    if "base_url" in changes and changes["base_url"] is not None:
        changes["base_url"] = str(changes["base_url"]).rstrip("/")
    if changes.get("is_default") is True and not changes.get("enabled", provider.enabled):
        raise HTTPException(status_code=422, detail="A disabled provider cannot be the default")
    if changes.get("is_default") is True:
        db.query(ProviderCredential).filter(
            ProviderCredential.workspace_id == workspace.id
        ).update({ProviderCredential.is_default: False})
    for key, value in changes.items():
        setattr(provider, key, value)
    db.commit()
    db.refresh(provider)
    return provider


@router.delete("/providers/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_provider(provider_id: str, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    provider = find_provider(db, workspace, provider_id)
    was_default = provider.is_default
    db.delete(provider)
    db.commit()
    if was_default:
        replacement = db.scalar(
            select(ProviderCredential).where(
                ProviderCredential.workspace_id == workspace.id,
                ProviderCredential.enabled.is_(True),
            ).order_by(ProviderCredential.created_at.asc())
        )
        if replacement is not None:
            replacement.is_default = True
            db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/chat")
async def create_chat_completion(
    payload: ChatRequest,
    db: Session = Depends(get_db),
) -> dict:
    try:
        return await chat_completion(
            messages=[message.model_dump() for message in payload.messages],
            db=db,
            provider_name=payload.provider,
            model_name=payload.model,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
        )
    except GatewayError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
