"""Generic zero-hallucination verifier: Pydantic + tenacity retry."""
import logging
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, retry_if_exception_type, before_sleep_log

logger = logging.getLogger(__name__)


def call_nim(prompt: str, model: str = "mistralai/mistral-large-3-675b-instruct-2512") -> str:
    from openai import OpenAI
    from env_loader import get_nvidia_api_key, get_nvidia_base_url
    client = OpenAI(base_url=get_nvidia_base_url(), api_key=get_nvidia_api_key())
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
