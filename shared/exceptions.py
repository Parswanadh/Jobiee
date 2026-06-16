"""Application exceptions. Callers catch these at top-level __main__."""


class ScraperError(Exception):
    """Base error for all scraper pipeline failures. Message describes the issue."""
