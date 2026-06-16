"""Centralized secrets loader. Loads .env once, exposes typed getters.

Usage:
    from env_loader import get_working_gemini_keys, get_nvidia_api_key
    keys = get_working_gemini_keys()
"""

import os
import threading
import logging
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor, as_completed

load_dotenv()

logger = logging.getLogger(__name__)


def _raw_gemini_keys() -> list[str]:
    """All Gemini API keys from .env without health check."""
    raw = os.environ.get("GEMINI_API_KEYS", "")
    return [k.strip() for k in raw.split(",") if k.strip()]


# Cache for healthy keys — tested once per process
_working_keys_cache: list[str] | None = None
_health_lock = threading.Lock()


def _test_key(key: str) -> tuple[str, bool]:
    """Ping Gemini 2.5 Flash with one key. Returns (key, alive)."""
    try:
        from google import genai as _genai
        client = _genai.Client(api_key=key, http_options={'timeout': 5})
        client.models.generate_content(
            model="gemini-2.5-flash",
            contents="ok",
        )
        return key, True
    except Exception:
        return key, False


def get_working_gemini_keys() -> list[str]:
    """Gemini keys that respond. Tests all .env keys once, caches."""
    global _working_keys_cache
    if _working_keys_cache is not None:
        return _working_keys_cache

    with _health_lock:
        if _working_keys_cache is not None:
            return _working_keys_cache

        candidates = _raw_gemini_keys()
        if not candidates:
            _working_keys_cache = []
            return _working_keys_cache

        alive: list[str] = []
        dead: list[str] = []

        with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
            futures = {pool.submit(_test_key, k): k for k in candidates}
            for future in as_completed(futures):
                key, ok = future.result()
                if ok:
                    alive.append(key)
                else:
                    dead.append(key)

        if dead:
            logger.warning(f"Dead Gemini keys (will be skipped): {len(dead)} of {len(candidates)}")

        _working_keys_cache = alive
        return alive


def get_gemini_keys() -> list[str]:
    """Alias for get_working_gemini_keys. Only returns alive keys."""
    return get_working_gemini_keys()


def get_gemini_key() -> str:
    """Primary live Gemini key (first alive key from pool)."""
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
        "NIM_ENRICH_MODEL",
        "mistralai/mistral-large-3-675b-instruct-2512",
    )


def get_nim_coldmail_model() -> str:
    return os.environ.get(
        "NIM_COLDMAIL_MODEL", "meta/llama-3.3-70b-instruct"
    )


def get_nim_india_model() -> str:
    return os.environ.get("NIM_INDIA_MODEL", "sarvamai/sarvam-m")
