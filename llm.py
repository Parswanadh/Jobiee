"""Unified LLM interface. One generate() method, pluggable adapters."""

import logging
from typing import Optional
from tenacity import retry, stop_after_attempt, retry_if_exception_type, before_sleep_log
from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)


class LLMAdapter:
    def generate(self, prompt: str, model: str = "", max_tokens: int = 2048,
                 temperature: float = 0.3) -> str:
        raise NotImplementedError


class GeminiAdapter(LLMAdapter):
    def _get_client(self):
        from env_loader import get_gemini_key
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
            from env_loader import get_nvidia_api_key, get_nvidia_base_url
            self._client = OpenAI(
                base_url=get_nvidia_base_url(),
                api_key=get_nvidia_api_key(),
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


class LLMClient:
    def __init__(self):
        self._adapters = {"gemini": GeminiAdapter(), "nim": NIMAdapter()}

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
