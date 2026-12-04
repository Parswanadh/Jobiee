"""Delegates to llm.get_client() for backward compatibility."""
from pipeline.llm import get_client


def generate_verified(prompt, model_class, model="nim"):
    return get_client().generate_verified(prompt, model_class, model)


def call_nim(prompt: str, model: str = "") -> str:
    """Call NIM. model='meta/llama-3.3-70b-instruct' or 'nim' or ''."""
    if model in ("", "gemini", "nim"):
        model_arg = model or "nim"
    else:
        model_arg = f"nim:{model}"
    return get_client().generate(prompt, model=model_arg)
