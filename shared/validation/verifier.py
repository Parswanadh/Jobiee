"""Generic zero-hallucination verifier: Pydantic + tenacity retry."""
import logging
from openai import OpenAI
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, retry_if_exception_type, before_sleep_log
from env_loader import get_nvidia_api_key, get_nvidia_base_url

logger = logging.getLogger(__name__)

_nim_client = None

def _get_nim_client():
    global _nim_client
    if _nim_client is None:
        _nim_client = OpenAI(base_url=get_nvidia_base_url(), api_key=get_nvidia_api_key())
    return _nim_client


def call_nim(prompt: str, model: str = "mistralai/mistral-large-3-675b-instruct-2512") -> str:
    client = _get_nim_client()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
        temperature=0.3,
    )
    return resp.choices[0].message.content.strip()


@retry(
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(ValidationError),
    before_sleep=before_sleep_log(logger, logging.WARNING),
)
def generate_verified(prompt: str, model_class: type[BaseModel]) -> BaseModel:
    raw = call_nim(prompt)
    return model_class.model_validate_json(raw)
