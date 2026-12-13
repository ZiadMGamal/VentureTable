import os

from .base import LLMError
from .fake import FakeLLMClient
from .fallback import FallbackLLMClient
from .openai_compat import OpenAICompatClient

# provider -> (base_url env, api_key env, model env)
PROVIDERS = {
    'nvidia': ('NVIDIA_BASE_URL', 'NVIDIA_API_KEY', 'NVIDIA_MODEL'),
    'groq': ('GROQ_BASE_URL', 'GROQ_API_KEY', 'GROQ_MODEL'),
}


def build_llm_client():
    if os.getenv('LLM_USE_FAKE', '').lower() == 'true':
        return FakeLLMClient()
    names = [n.strip() for n in os.getenv('LLM_PROVIDERS', 'nvidia,groq').split(',')]
    clients = []
    for n in names:
        if n not in PROVIDERS:
            continue
        url_k, key_k, model_k = PROVIDERS[n]
        if os.getenv(url_k) and os.getenv(key_k) and os.getenv(model_k):
            clients.append(OpenAICompatClient(os.environ[url_k], os.environ[key_k], os.environ[model_k]))
    if not clients:
        if os.getenv('LLM_ALLOW_FAKE_FALLBACK', 'true').lower() != 'false':
            return FakeLLMClient()
        raise LLMError('no LLM provider configured (set .env or LLM_USE_FAKE=true)')
    return FallbackLLMClient(clients)
