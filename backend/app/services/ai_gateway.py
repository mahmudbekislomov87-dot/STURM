from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    base_url: str
    api_key: str
    model: str
    enabled: bool = True


class GatewayError(Exception):
    """Raised when no configured AI provider can complete a request."""


def get_providers() -> list[ProviderConfig]:
    providers: list[ProviderConfig] = []
    for item in settings.configured_ai_providers():
        try:
            provider = ProviderConfig(
                name=str(item["name"]).strip(),
                base_url=str(item["base_url"]).rstrip("/"),
                api_key=str(item["api_key"]),
                model=str(item["model"]),
                enabled=bool(item.get("enabled", True)),
            )
        except (KeyError, TypeError):
            continue
        if provider.name and provider.base_url and provider.api_key and provider.model:
            providers.append(provider)
    return providers


def public_provider_list() -> list[dict[str, Any]]:
    """Return safe provider metadata; never return credentials."""
    return [
        {
            "name": provider.name,
            "model": provider.model,
            "enabled": provider.enabled,
            "configured": True,
        }
        for provider in get_providers()
    ]


async def chat_completion(
    *,
    messages: list[dict[str, str]],
    provider_name: str | None = None,
    model_name: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 800,
) -> dict[str, Any]:
    providers = [provider for provider in get_providers() if provider.enabled]
    if not providers:
        raise GatewayError("No AI providers are configured.")

    preferred_name = provider_name or settings.ai_default_provider
    if preferred_name:
        preferred = [p for p in providers if p.name == preferred_name]
        remaining = [p for p in providers if p.name != preferred_name]
        providers = preferred + remaining
        if not preferred:
            raise GatewayError(f"Requested provider '{preferred_name}' is not configured or enabled.")

    failures: list[str] = []
    timeout = httpx.Timeout(45.0, connect=10.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        for provider in providers:
            selected_model = model_name or provider.model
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
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                failures.append(f"{provider.name}: {type(exc).__name__}")
                continue

    raise GatewayError("All configured AI providers failed: " + "; ".join(failures))
