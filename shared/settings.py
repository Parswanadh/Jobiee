"""Unified settings access. Re-exports env_loader + key config constants.

Usage:
    from shared.settings import get_settings

    s = get_settings()
    s.gemini_keys      # list[str]
    s.gemini_key       # str
    s.nvidia_api_key   # str
    s.gemini_model     # str
    s.excel_columns    # list[str]
    s.search_queries   # list[str]
    s.known_companies  # list[dict]
"""

from pipeline.config import (
    EXCEL_COLUMNS,
    KNOWN_AI_COMPANIES_BANGALORE,
    REQUEST_DELAY_MAX,
    REQUEST_DELAY_MIN,
    SEARCH_QUERIES,
)
from pipeline.env_loader import (
    get_gemini_key,
    get_gemini_keys,
    get_gemini_model,
    get_github_token,
    get_nim_coldmail_model,
    get_nim_discovery_model,
    get_nim_enrich_model,
    get_nim_india_model,
    get_nvidia_api_key,
    get_nvidia_base_url,
    get_smtp_password,
)


class Settings:
    """Read-only settings access. All values loaded lazily from .env / config.py."""

    @property
    def gemini_keys(self) -> list[str]:
        """All Gemini API keys from .env."""
        return get_gemini_keys()

    @property
    def gemini_key(self) -> str:
        """Primary Gemini API key from .env."""
        return get_gemini_key()

    @property
    def nvidia_api_key(self) -> str:
        """NVIDIA NIM API key for LLM calls."""
        return get_nvidia_api_key()

    @property
    def nvidia_base_url(self) -> str:
        """NVIDIA NIM base URL."""
        return get_nvidia_base_url()

    @property
    def smtp_password(self) -> str:
        """SMTP password for sending cold emails."""
        return get_smtp_password()

    @property
    def github_token(self) -> str:
        """GitHub personal access token for API calls."""
        return get_github_token()

    @property
    def gemini_model(self) -> str:
        """Gemini model name for enrichment."""
        return get_gemini_model()

    @property
    def nim_discovery_model(self) -> str:
        """NIM model name for dev discovery."""
        return get_nim_discovery_model()

    @property
    def nim_enrich_model(self) -> str:
        """NIM model name for company enrichment."""
        return get_nim_enrich_model()

    @property
    def nim_coldmail_model(self) -> str:
        """NIM model name for cold email generation."""
        return get_nim_coldmail_model()

    @property
    def nim_india_model(self) -> str:
        """NIM model name for India-specific tasks."""
        return get_nim_india_model()

    @property
    def excel_columns(self) -> list[str]:
        """Excel column headers for company export."""
        return EXCEL_COLUMNS

    @property
    def search_queries(self) -> list[str]:
        """Search queries for company scraping."""
        return SEARCH_QUERIES

    @property
    def known_companies(self) -> list[dict]:
        """Known Bangalore AI companies for targeted scraping."""
        return KNOWN_AI_COMPANIES_BANGALORE

    @property
    def request_delay_min(self) -> int:
        """Minimum delay (seconds) between requests."""
        return REQUEST_DELAY_MIN

    @property
    def request_delay_max(self) -> int:
        """Maximum delay (seconds) between requests."""
        return REQUEST_DELAY_MAX


_settings = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
