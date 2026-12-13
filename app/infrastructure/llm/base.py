from typing import Iterator, Optional, Protocol


class LLMError(Exception):
    pass


class LLMClient(Protocol):
    def complete(self, prompt: str, *, system: Optional[str] = None,
                 temperature: float = 0.2, max_tokens: int = 800) -> str: ...

    def stream(self, prompt: str, *, system: Optional[str] = None,
               temperature: float = 0.5, max_tokens: int = 800) -> Iterator[str]: ...
