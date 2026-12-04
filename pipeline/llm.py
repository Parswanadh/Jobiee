"""Unified LLM interface. One generate() method, pluggable adapters."""

import logging
import threading

from pydantic import BaseModel, ValidationError
from tenacity import before_sleep_log, retry, retry_if_exception_type, stop_after_attempt

logger = logging.getLogger(__name__)


class LLMAdapter:
    def generate(self, prompt: str, model: str = "", max_tokens: int = 2048,
                 temperature: float = 0.3) -> str:
        raise NotImplementedError


class GeminiAdapter(LLMAdapter):
    def _get_client(self):
        from pipeline.env_loader import get_gemini_key
        key = get_gemini_key()
        if not key:
            return None
        from google import genai
        return genai.Client(api_key=key)

    def generate(self, prompt: str, model: str = "gemini-2.5-flash",
                 max_tokens: int = 8192, temperature: float = 0.3) -> str:
        client = self._get_client()
        if not client:
            raise RuntimeError("No alive Gemini keys available")
        resp = client.models.generate_content(model=model, contents=prompt)
        return resp.text.strip()


class NIMAdapter(LLMAdapter):
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            from openai import OpenAI

            from pipeline.env_loader import get_nvidia_api_key, get_nvidia_base_url
            self._client = OpenAI(
                base_url=get_nvidia_base_url(),
                api_key=get_nvidia_api_key(),
                timeout=30,
            )
        return self._client

    def generate(self, prompt: str, model: str = "mistralai/mistral-large-3-675b-instruct-2512",
                 max_tokens: int = 2048, temperature: float = 0.3) -> str:
        client = self._get_client()
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return resp.choices[0].message.content.strip()


class DeepSeekAdapter(LLMAdapter):
    _thread_local = threading.local()

    def _get_client(self):
        existing = getattr(self._thread_local, "client", None)
        if existing is not None:
            return existing
        from openai import OpenAI

        from pipeline.env_loader import get_deepseek_api_key, get_deepseek_base_url
        key = get_deepseek_api_key()
        if not key:
            raise RuntimeError("No DeepSeek API key set in .env (DEEPSEEK_API_KEY)")
        client = OpenAI(
            base_url=get_deepseek_base_url(),
            api_key=key,
            timeout=30,
        )
        self._thread_local.client = client
        return client

    def generate(self, prompt: str, model: str = "deepseek-v4-flash",
                 max_tokens: int = 8192, temperature: float = 0.3) -> str:
        client = self._get_client()
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        msg = resp.choices[0].message
        content = (msg.content or "").strip()
        return content


class LLMClient:
    def __init__(self):
        self._adapters = {"gemini": GeminiAdapter(), "nim": NIMAdapter(), "deepseek": DeepSeekAdapter()}

    def generate(self, prompt: str, model: str = "nim", max_tokens: int = 2048,
                 temperature: float = 0.3) -> str:
        adapter_name = model
        model_name = ""
        if ":" in model:
            adapter_name, model_name = model.split(":", 1)
        adapter = self._adapters.get(adapter_name)
        if not adapter:
            raise ValueError(f"Unknown adapter '{adapter_name}'. Use 'gemini' or 'nim'.")
        return adapter.generate(prompt, model=model_name, max_tokens=max_tokens,
                                temperature=temperature)

    @retry(
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(ValidationError),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def generate_verified(self, prompt: str, model_class: type[BaseModel],
                          model: str = "nim") -> BaseModel:
        raw = self.generate(prompt, model=model)
        return model_class.model_validate_json(raw)


_client = None

def get_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
