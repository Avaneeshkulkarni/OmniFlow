from abc import ABC, abstractmethod
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)


class LLMResult(BaseModel):
    provider: str
    model: str
    content: str
    is_simulated: bool = False
    raw: dict[str, Any] = {}


class LLMProvider(ABC):
    """Provider-independent LLM interface. Business logic must depend only on this."""

    @abstractmethod
    async def generate(self, prompt: str, system_prompt: str | None = None) -> LLMResult:
        """Generate a text completion."""

    @abstractmethod
    async def generate_structured(
        self, prompt: str, schema: type[T], system_prompt: str | None = None
    ) -> T:
        """Generate a validated Pydantic structured output."""

    @abstractmethod
    async def invoke_tool(
        self,
        prompt: str,
        tools: list[dict[str, Any]],
        system_prompt: str | None = None,
    ) -> dict[str, Any]:
        """Invoke an LLM with tool definitions."""


class MockLLMProvider(LLMProvider):
    """Deterministic offline LLM provider used when API keys are not configured or in tests."""

    def __init__(self, model: str = "mock-omniflow-v1") -> None:
        self.model = model

    async def generate(self, prompt: str, system_prompt: str | None = None) -> LLMResult:
        return LLMResult(
            provider="mock",
            model=self.model,
            is_simulated=True,
            content=f"[SIMULATED LLM RESPONSE] Processed objective: {prompt[:200]}",
        )

    async def generate_structured(
        self, prompt: str, schema: type[T], system_prompt: str | None = None
    ) -> T:
        return schema.model_validate({})

    async def invoke_tool(
        self,
        prompt: str,
        tools: list[dict[str, Any]],
        system_prompt: str | None = None,
    ) -> dict[str, Any]:
        return {
            "provider": "mock",
            "is_simulated": True,
            "tool_calls": [],
            "message": f"[SIMULATED] No external LLM key configured for: {prompt[:120]}",
        }


class GeminiLLMProvider(LLMProvider):
    """Google Gemini REST API adapter."""

    def __init__(self, api_key: str, model: str = "gemini-3.5-flash-lite") -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, prompt: str, system_prompt: str | None = None) -> LLMResult:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        contents = []
        if system_prompt:
            contents.append({"role": "user", "parts": [{"text": f"System: {system_prompt}"}]})
        contents.append({"role": "user", "parts": [{"text": prompt}]})

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, params={"key": self.api_key}, json={"contents": contents})
            resp.raise_for_status()
            data = resp.json()

        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        return LLMResult(
            provider="gemini",
            model=self.model,
            content=text,
            is_simulated=False,
            raw=data,
        )

    async def generate_structured(
        self, prompt: str, schema: type[T], system_prompt: str | None = None
    ) -> T:
        schema_prompt = (
            f"{prompt}\n\nRespond ONLY with valid JSON matching this schema:\n"
            f"{schema.model_json_schema()}"
        )
        res = await self.generate(schema_prompt, system_prompt=system_prompt)
        return schema.model_validate_json(res.content)

    async def invoke_tool(
        self,
        prompt: str,
        tools: list[dict[str, Any]],
        system_prompt: str | None = None,
    ) -> dict[str, Any]:
        res = await self.generate(prompt, system_prompt=system_prompt)
        return {"provider": "gemini", "content": res.content, "tool_calls": []}


class OpenAILLMProvider(LLMProvider):
    """OpenAI Chat Completions REST API adapter."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.model = model

    async def generate(self, prompt: str, system_prompt: str | None = None) -> LLMResult:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "messages": messages},
            )
            resp.raise_for_status()
            data = resp.json()

        text = data["choices"][0]["message"]["content"]
        return LLMResult(
            provider="openai",
            model=self.model,
            content=text,
            is_simulated=False,
            raw=data,
        )

    async def generate_structured(
        self, prompt: str, schema: type[T], system_prompt: str | None = None
    ) -> T:
        schema_prompt = (
            f"{prompt}\n\nRespond ONLY with valid JSON matching this schema:\n"
            f"{schema.model_json_schema()}"
        )
        res = await self.generate(schema_prompt, system_prompt=system_prompt)
        return schema.model_validate_json(res.content)

    async def invoke_tool(
        self,
        prompt: str,
        tools: list[dict[str, Any]],
        system_prompt: str | None = None,
    ) -> dict[str, Any]:
        res = await self.generate(prompt, system_prompt=system_prompt)
        return {"provider": "openai", "content": res.content, "tool_calls": []}


def get_llm_provider(preferred: str | None = None) -> LLMProvider:
    """Factory returning the configured LLM provider, falling back safely to MockLLMProvider."""
    settings = get_settings()
    choice = (preferred or settings.DEFAULT_LLM_PROVIDER).lower()

    if choice == "gemini" and settings.GEMINI_API_KEY:
        return GeminiLLMProvider(api_key=settings.GEMINI_API_KEY, model=settings.GEMINI_MODEL)
    if choice == "openai" and settings.OPENAI_API_KEY:
        return OpenAILLMProvider(api_key=settings.OPENAI_API_KEY, model=settings.OPENAI_MODEL)
    return MockLLMProvider()
