"""Score discovered devs into 3 tiers using NIM call."""

import json
import logging
from shared.validation.verifier import call_nim

logger = logging.getLogger(__name__)

TIER_PROMPT = """You are a tech recruiter scoring senior developer profiles.
Classify this developer into tier 1, 2, or 3:

- Tier 1 (high fame, ~5% reply rate): >5K GitHub stars, >100 paper citations, known founder/VP/C-suite
- Tier 2 (medium fame, ~15-25% reply rate): 500-5K stars, 10-100 citations, senior eng at known AI company
- Tier 3 (low fame high capability, ~30-50% reply rate): <500 stars but strong technical profile

Return ONLY a JSON object: {{"tier": 1|2|3, "reason": "one-line justification"}}

Developer: {name}
Source: {source}
Profile: {profile_url}
Tags: {tags}
"""


def score_dev(dev: dict) -> dict:
    prompt = TIER_PROMPT.format(
        name=dev.get("full_name", "Unknown"),
        source=dev.get("source", "unknown"),
        profile_url=dev.get("profile_url", ""),
        tags=dev.get("expertise_tags", ""),
    )
    try:
        raw = call_nim(prompt, model="meta/llama-3.3-70b-instruct")
        data = json.loads(raw)
        dev["tier"] = data.get("tier", 3)
    except Exception as e:
        logger.warning(f"Scorer failed for {dev.get('full_name')}: {e}. Default tier=3.")
        dev["tier"] = 3
    return dev


def score_all(devs: list[dict]) -> list[dict]:
    return [score_dev(d) for d in devs]
