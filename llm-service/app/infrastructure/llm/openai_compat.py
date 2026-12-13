import time

from openai import APIError, OpenAI

from .base import LLMError
from .cleaning import strip_think, strip_think_stream


class OpenAICompatClient:
    """Works with any OpenAI-compatible endpoint (NVIDIA, Groq, OpenRouter, Ollama...).

    Reasoning models spend tokens on thinking, so the default max_tokens is high
    and <think> blocks are removed from the reply.
    """

    def __init__(self, base_url, api_key, model, timeout=120, max_retries=2):
        self.client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout)
        self.model = model
        self.max_retries = max_retries

    def _messages(self, prompt, system):
        msgs = [{'role': 'system', 'content': system}] if system else []
        return msgs + [{'role': 'user', 'content': prompt}]

    def complete(self, prompt, *, system=None, temperature=0.2, max_tokens=2500):
        for attempt in range(self.max_retries + 1):
            try:
                r = self.client.chat.completions.create(
                    model=self.model, messages=self._messages(prompt, system),
                    temperature=temperature, max_tokens=max_tokens)
                return strip_think(r.choices[0].message.content or '')
            except APIError as e:
                if attempt == self.max_retries:
                    raise LLMError(str(e)) from e
                time.sleep(2 ** attempt)

    def stream(self, prompt, *, system=None, temperature=0.5, max_tokens=1500):
        def raw():
            s = self.client.chat.completions.create(
                model=self.model, messages=self._messages(prompt, system),
                temperature=temperature, max_tokens=max_tokens, stream=True)
            for chunk in s:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        try:
            yield from strip_think_stream(raw())
        except APIError as e:
            raise LLMError(str(e)) from e
