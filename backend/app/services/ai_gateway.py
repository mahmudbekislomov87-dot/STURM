from dataclasses import dataclass, replace
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decrypt_secret
from app.db.models import ProviderCredential, Workspace


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    base_url: str
    api_key: str
    model: str
    enabled: bool = True
    is_default: bool = False
    source: str = "environment"
    id: str | None = None


class GatewayError(Exception):
    """Raised when no configured AI provider can complete a request."""


def get_providers(db: Session | None = None) -> list[ProviderConfig]:
    by_name: dict[str, ProviderConfig] = {}
    for item in settings.configured_ai_providers():
        try:
            provider = ProviderConfig(
                name=str(item["name"]).strip(),
                base_url=str(item["base_url"]).rstrip("/"),
                api_key=str(item["api_key"]),
                model=str(item["model"]),
                enabled=bool(item.get("enabled", True)),
                is_default=str(item["name"]) == settings.ai_default_provider,
                source="environment",
            )
        except (KeyError, TypeError):
            continue
        if provider.name and provider.base_url and provider.api_key and provider.model:
            by_name[provider.name] = provider

    if db is not None:
        workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
        if workspace is not None:
            records = db.scalars(
                select(ProviderCredential).where(ProviderCredential.workspace_id == workspace.id)
            ).all()
            for record in records:
                try:
                    secret = decrypt_secret(record.api_key_encrypted)
                except ValueError:
                    continue
                by_name[record.name] = ProviderConfig(
                    name=record.name,
                    base_url=record.base_url.rstrip("/"),
                    api_key=secret,
                    model=record.model,
                    enabled=record.enabled,
                    is_default=record.is_default,
                    source="workspace",
                    id=record.id,
                )

    if any(provider.is_default and provider.enabled and provider.source == "workspace" for provider in by_name.values()):
        by_name = {
            name: (provider if provider.source == "workspace" else replace(provider, is_default=False))
            for name, provider in by_name.items()
        }

    return sorted(by_name.values(), key=lambda item: item.is_default, reverse=True)


def public_provider_list(db: Session | None = None) -> list[dict[str, Any]]:
    """Return safe provider metadata; never return credentials."""
    return [
        {
            "id": provider.id,
            "name": provider.name,
            "base_url": provider.base_url,
            "model": provider.model,
            "enabled": provider.enabled,
            "configured": True,
            "is_default": provider.is_default,
            "source": provider.source,
        }
        for provider in get_providers(db)
    ]


async def chat_completion(
    *,
    messages: list[dict[str, str]],
    db: Session | None = None,
    provider_name: str | None = None,
    model_name: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 800,
) -> dict[str, Any]:
    providers = [provider for provider in get_providers(db) if provider.enabled]
    if not providers:
        raise GatewayError("No AI providers are configured.")

    preferred_name = provider_name or next(
        (provider.name for provider in providers if provider.is_default),
        settings.ai_default_provider,
    )
    if preferred_name:
        preferred = [p for p in providers if p.name == preferred_name]
        if provider_name and not preferred:
            raise GatewayError(f"Requested provider '{preferred_name}' is not configured or enabled.")
        if not preferred:
            preferred_name = providers[0].name
            preferred = [providers[0]]
        remaining = [p for p in providers if p.name != preferred_name]
        providers = preferred + remaining
    else:
        preferred_name = providers[0].name

    failures: list[str] = []
    timeout = httpx.Timeout(45.0, connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        for provider in providers:
            selected_model = model_name if model_name and provider.name == (provider_name or preferred_name) else provider.model
            try:
                response = await client.post(
                    f"{provider.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {provider.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": selected_model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                )
                response.raise_for_status()
                data = response.json()
                choices = data.get("choices", [])
                if not choices:
                    raise ValueError("Provider returned no choices")
                message = choices[0].get("message", {})
                return {
                    "provider": provider.name,
                    "model": selected_model,
                    "message": message,
                    "usage": data.get("usage"),
                    "fallback_used": bool(failures),
                }
            except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
                failures.append(f"{provider.name}: {type(exc).__name__}")
                continue

    raise GatewayError("All configured AI providers failed: " + "; ".join(failures))
