"""Anthropic provider implementation."""

from typing import Any

from app.providers.base import (
    EmbeddingResult,
    GenerateResult,
    LLMProvider,
    ProviderRegistry,
)


class AnthropicProvider(LLMProvider):
    """Anthropic implementation using Anthropic SDK."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-5-sonnet-20241022",
    ):
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def generate(
        self,
        prompt: str,
        *,
        model: str | None = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
        **options: Any,
    ) -> GenerateResult:
        response = await self.client.messages.create(
            model=model or self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
            **options,
        )
        return GenerateResult(
            content=response.content[0].text if response.content else "",
            model=response.model,
            usage={
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
            finish_reason=response.stop_reason,
        )

    async def embed(self, text: str, **options: Any) -> EmbeddingResult:
        raise NotImplementedError("Anthropic does not provide embedding models")


ProviderRegistry.register_llm("anthropic", AnthropicProvider)