"""Delegates to llm.get_client() for backward compatibility."""
from llm import get_client

generate_verified = get_client().generate_verified
call_nim = lambda prompt, model="": get_client().generate(prompt, model=model)
