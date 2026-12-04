"""Centralized secrets loader. Loads .env once, exposes typed getters.

Gemini keys are NOT tested at startup. Use tools/check_gemini_keys.py
to test keys manually and update .env with only alive keys.
"""

import logging
import os

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def _raw_gemini_keys() -> list[str]:
    """All Gemini API keys from .env without health check."""
    raw = os.environ.get("GEMINI_API_KEYS", "")
    return [k.strip() for k in raw.split(",") if k.strip()]


def get_gemini_keys() -> list[str]:
    """All Gemini keys from .env. NOT health-checked at startup.
    Use tools/check_gemini_keys.py to test and filter dead keys."""
    return _raw_gemini_keys()


def get_gemini_key() -> str:
    """Primary Gemini key (first in .env list)."""
    keys = get_gemini_keys()
    return keys[0] if keys else ""


def get_nvidia_api_key() -> str:
    return os.environ.get("NVIDIA_API_KEY", "")


def get_nvidia_base_url() -> str:
    return os.environ.get(
        "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"
    )


def get_github_token() -> str:
    return os.environ.get("GITHUB_TOKEN", "")


def get_smtp_password() -> str:
    return os.environ.get("SMTP_PASSWORD", "")


def get_gemini_model() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


def get_nim_discovery_model() -> str:
    return os.environ.get(
        "NIM_DISCOVERY_MODEL", "meta/llama-3.3-70b-instruct"
    )


def get_nim_enrich_model() -> str:
    return os.environ.get(
        "NIM_ENRICH_MODEL", "meta/llama-3.1-405b-instruct"
    )


def get_nim_coldmail_model() -> str:
    return os.environ.get(
        "NIM_COLDMAIL_MODEL", "meta/llama-3.3-70b-instruct"
    )


def get_nim_india_model() -> str:
    return os.environ.get("NIM_INDIA_MODEL", "sarvamai/sarvam-m")


def get_deepseek_api_key() -> str:
    return os.environ.get("DEEPSEEK_API_KEY", "")


def get_deepseek_base_url() -> str:
    return os.environ.get(
        "DEEPSEEK_BASE_URL", "https://opencode.ai/zen/go/v1"
    )


def get_deepseek_model() -> str:
    return os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash-free")
