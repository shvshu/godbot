from typing import List, Dict, Any, AsyncIterator, Optional
from openai import AsyncOpenAI
import anthropic
from app.core.config import settings


class LLMService:
    """Service for LLM inference with streaming support."""

    def __init__(self):
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.anthropic_client = None

        if settings.ANTHROPIC_API_KEY:
            self.anthropic_client = anthropic.AsyncAnthropic(
                api_key=settings.ANTHROPIC_API_KEY
            )

    async def stream_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.8,
        max_tokens: int = 500
    ) -> AsyncIterator[str]:
        """
        Stream completion from LLM.

        Args:
            messages: Conversation messages
            model: Model to use (defaults to config)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Yields:
            Token strings
        """
        model = model or settings.DEFAULT_LLM_MODEL

        if model.startswith("gpt"):
            async for token in self._stream_openai(messages, model, temperature, max_tokens):
                yield token
        elif model.startswith("claude"):
            async for token in self._stream_anthropic(messages, model, temperature, max_tokens):
                yield token
        else:
            raise ValueError(f"Unsupported model: {model}")

    async def _stream_openai(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int
    ) -> AsyncIterator[str]:
        """Stream from OpenAI."""
        stream = await self.openai_client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def _stream_anthropic(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float,
        max_tokens: int
    ) -> AsyncIterator[str]:
        """Stream from Anthropic."""
        if not self.anthropic_client:
            raise ValueError("Anthropic API key not configured")

        # Convert messages format
        system_message = ""
        claude_messages = []

        for msg in messages:
            if msg["role"] == "system":
                system_message = msg["content"]
            else:
                claude_messages.append(msg)

        async with self.anthropic_client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_message,
            messages=claude_messages
        ) as stream:
            async for text in stream.text_stream:
                yield text

    async def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.8,
        max_tokens: int = 500
    ) -> str:
        """
        Non-streaming completion.

        Args:
            messages: Conversation messages
            model: Model to use
            temperature: Sampling temperature
            max_tokens: Maximum tokens

        Returns:
            Complete response text
        """
        tokens = []
        async for token in self.stream_completion(messages, model, temperature, max_tokens):
            tokens.append(token)

        return "".join(tokens)


# Singleton instance
llm_service = LLMService()
