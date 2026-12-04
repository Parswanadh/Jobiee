"""Zero-keys model router. Auto-detect, never require keys.

Order:
  opencode_zen > claude_cli > codex_sub > gemini/nim (env only) > offline
Logs active mode per call. Never logs secrets. Caps max_tokens.
Reuses session ID for caching. No OAuth re-implementation.
"""

from __future__ import annotations

import logging
import os
import shutil
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

MAX_TOKENS = {"score": 300, "tailor": 1200, "default": 800}

_session_id: str | None = None


def get_session_id() -> str:
    """Reuse session ID for caching (x-opencode-session). No secrets."""
    global _session_id
    env_sid = os.environ.get("X_OPENCODE_SESSION") or os.environ.get("OPENCODE_SESSION_ID")
    if env_sid:
        return env_sid
    if _session_id is None:
        _session_id = uuid.uuid4().hex[:16]
    return _session_id


def _has_env(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def detect_opencode_zen() -> bool:
    # OPENCODE_API_KEY is primary; legacy DEEPSEEK_* pointing at zen/go also counts.
    if _has_env("OPENCODE_API_KEY"):
        return True
    base = os.environ.get("DEEPSEEK_BASE_URL", "")
    return bool(base and "opencode.ai/zen" in base and _has_env("DEEPSEEK_API_KEY"))


def detect_claude_cli() -> bool:
    # Do NOT read OAuth tokens. Presence of `claude` CLI == Claude Agent login available.
    return shutil.which("claude") is not None


def detect_codex_sub() -> bool:
    if shutil.which("codex") is not None:
        return True
    # opencode auth file existence only — never read contents (may hold OAuth).
    for p in [
        Path.home() / ".local/share/opencode/auth.json",
        Path.home() / ".config/opencode/auth.json",
    ]:
        try:
            if p.exists():
                return True
        except Exception:
            continue
    return False


def _has_gemini() -> bool:
    try:
        from pipeline.env_loader import get_gemini_key

        return bool(get_gemini_key())
    except Exception:
        return False


def _has_nim() -> bool:
    try:
        from pipeline.env_loader import get_nvidia_api_key

        return bool(get_nvidia_api_key())
    except Exception:
        return False


def resolve_mode() -> str:
    """opencode_zen | claude_cli | codex_sub | gemini | nim | offline"""
    if detect_opencode_zen():
        return "opencode_zen"
    if detect_claude_cli():
        return "claude_cli"
    if detect_codex_sub():
        return "codex_sub"
    if _has_gemini():
        return "gemini"
    if _has_nim():
        return "nim"
    return "offline"


def cap_for_task(task: str) -> int:
    return MAX_TOKENS.get(task, MAX_TOKENS["default"])


def generate(prompt: str, task: str = "default", model: str = "") -> tuple[str, str]:
    """Try routed LLM. Returns (text, mode). Raises on offline/no-keys so callers use fallback.

    Never logs prompt/secrets — only mode + task + session.
    """
    mode = resolve_mode()
    max_tokens = cap_for_task(task)
    sid = get_session_id()
    logger.info("router mode=%s task=%s max_tokens=%d sid=%s", mode, task, max_tokens, sid)

    if mode == "offline":
        raise RuntimeError("offline: no keys/CLI — use deterministic fallback")

    if mode == "opencode_zen":
        return _gen_opencode_zen(prompt, max_tokens, sid), mode
    if mode == "claude_cli":
        return _gen_claude_cli(prompt, max_tokens), mode
    if mode == "codex_sub":
        return _gen_codex_cli(prompt, max_tokens), mode
    # gemini/nim via existing adapters
    return _gen_env_llm(prompt, task, model or mode, max_tokens), mode


def _gen_opencode_zen(prompt: str, max_tokens: int, sid: str) -> str:
    from openai import OpenAI

    api_key = os.environ.get("OPENCODE_API_KEY", "") or os.environ.get("DEEPSEEK_API_KEY", "")
    base_url = os.environ.get("OPENCODE_BASE_URL", "") or os.environ.get(
        "DEEPSEEK_BASE_URL", "https://opencode.ai/zen/go/v1"
    )
    model = os.environ.get("OPENCODE_MODEL", "") or os.environ.get("DEEPSEEK_MODEL", "opencode-go/big-pickle")
    if not api_key:
        raise RuntimeError("opencode_zen: missing key")
    client = OpenAI(base_url=base_url, api_key=api_key, timeout=30)
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=0.3,
        extra_headers={"x-opencode-session": sid},
    )
    return (resp.choices[0].message.content or "").strip()


def _gen_claude_cli(prompt: str, max_tokens: int) -> str:
    import subprocess

    # Shell out to `claude` (uses `claude auth login` session). Never read tokens.
    # NOTE: this claude version has no --max-tokens flag: cap via prompt size
    # (callers strip/truncate JD) + truncate output below.
    proc = subprocess.run(
        ["claude", "-p", prompt],
        capture_output=True,
        text=True,
        timeout=90,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"claude CLI failed rc={proc.returncode}: {(proc.stderr or '')[:200]}")
    out = (proc.stdout or "").strip()
    if not out:
        raise RuntimeError("claude CLI empty output")
    return out[:12000]


def _gen_codex_cli(prompt: str, max_tokens: int) -> str:
    import subprocess

    # Best-effort Codex CLI; falls back to error so router continues to env/offline.
    for cmd in (["codex", "exec", "--skip-git-repo-check", prompt], ["codex", "exec", prompt]):
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if proc.returncode == 0 and (proc.stdout or "").strip():
                return proc.stdout.strip()[:12000]
        except FileNotFoundError:
            break
        except Exception:
            continue
    raise RuntimeError("codex CLI unavailable/failed")


def _gen_env_llm(prompt: str, task: str, mode: str, max_tokens: int) -> str:
    from pipeline.llm import get_client

    client = get_client()
    # enforce caps even if caller passes larger model string
    model_arg = "gemini" if mode == "gemini" else "nim"
    return client.generate(prompt, model=model_arg, max_tokens=max_tokens)
