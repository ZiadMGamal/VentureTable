"""LLM Client - OpenAI-compatible client with mock mode support."""
import os
from typing import AsyncGenerator, Optional, Union
import httpx
import json


class LLMClient:
    """OpenAI-compatible chat client. Supports mock mode for offline demos."""

    def __init__(self):
        self.base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.api_key = os.getenv("LLM_API_KEY")
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        self.mode = os.getenv("LLM_MODE", "mock")  # "mock" or "live"

        # For mock mode, use the mock client
        if self.mode == "mock":
            from app.infrastructure.llm.mock import MockLLMClient
            self._mock = MockLLMClient()
        else:
            self._mock = None
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
                timeout=60.0
            )

    async def stream_chat(
        self, messages: list[dict], language: str = "en"
    ) -> AsyncGenerator[dict, None]:
        """Stream chat response from LLM."""
        if self.mode == "mock":
            async for chunk in self._mock.stream_chat(messages, language):
                yield chunk
        else:
            async for chunk in self._stream_live(messages):
                yield chunk

    async def _stream_live(self, messages: list[dict]) -> AsyncGenerator[dict, None]:
        """Stream from live OpenAI-compatible API."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "temperature": 0.3,
            "max_tokens": 2000
        }

        try:
            async with self._client.stream("POST", "/chat/completions", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            yield {"content": "", "done": True}
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield {"content": content, "done": False}
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            # Fallback to mock on error
            if self._mock:
                async for chunk in self._mock.stream_chat(messages, "en"):
                    yield chunk
            else:
                yield {"content": f"Error: {str(e)}", "done": True}

    async def close(self):
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()


# Global client instance
_client: Union[LLMClient, None] = None


def get_llm_client() -> LLMClient:
    """Get or create global LLM client."""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client

