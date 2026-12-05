"""Local profile store. Single source of truth for 'tell about yourself'.

Stores ~/.jobiee/profile.json (or $JOBIEE_HOME/profile.json).
No secrets here — only skills, interests, target roles, resume text.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path


def home_dir() -> Path:
    base = (
        os.environ.get("JOBIEE_HOME")
        or os.environ.get("JOBFINDER_HOME")  # legacy, pre-rename
        or str(Path.home() / ".jobiee")
    )
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    # one-time migration from pre-rename location
    try:
        old = Path.home() / ".jobiee"
        legacy = Path.home() / ".jobfinder"
        if p == old and not (old / "profile.json").exists() and (legacy / "profile.json").exists():
            (old / "profile.json").write_text(
                (legacy / "profile.json").read_text(encoding="utf-8"), encoding="utf-8"
            )
    except Exception:
        pass
    return p


def profile_path() -> Path:
    return home_dir() / "profile.json"


@dataclass
class Profile:
    full_name: str = ""
    email: str = ""
    target_roles: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    interests: list[str] = field(default_factory=list)
    location: str = "Bengaluru"
    remote_ok: bool = True
    experience_years: float = 0.0
    resume_text: str = ""
    projects: list[str] = field(default_factory=list)
    college: str = ""
    major: str = ""
    phone: str = ""
    github_url: str = ""
    linkedin_url: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Profile":
        # tolerate legacy user_profile.json shape
        if "personal_info" in d:
            pi = d.get("personal_info", {})
            skills_d = d.get("skills", {})
            flat_skills: list[str] = []
            for v in skills_d.values():
                if isinstance(v, list):
                    flat_skills.extend([str(x) for x in v])
            return cls(
                full_name=str(pi.get("full_name", "")),
                email=str(pi.get("email", "")),
                target_roles=[str(d.get("target_role", ""))] if d.get("target_role") else [],
                skills=flat_skills[:40],
                location="Bengaluru",
                resume_text="",
                projects=[p.get("title", "") for p in d.get("projects", []) if isinstance(p, dict)],
                college=str(pi.get("college", "") or ""),
                major=str(
                    pi.get("degree", "") or pi.get("specialization", "") or pi.get("major", "") or ""
                ),
                phone=str(pi.get("phone", "") or ""),
                github_url=str(
                    pi.get("github_url", "") or d.get("github_url", "") or ""
                ),
                linkedin_url=str(
                    pi.get("linkedin_url", "") or d.get("linkedin_url", "") or ""
                ),
            )
        return cls(
            full_name=str(d.get("full_name", "")),
            email=str(d.get("email", "")),
            target_roles=list(d.get("target_roles", []) or []),
            skills=list(d.get("skills", []) or []),
            interests=list(d.get("interests", []) or []),
            location=str(d.get("location", "Bengaluru")),
            remote_ok=bool(d.get("remote_ok", True)),
            experience_years=float(d.get("experience_years", 0.0) or 0.0),
            resume_text=str(d.get("resume_text", "")),
            projects=list(d.get("projects", []) or []),
            college=str(d.get("college", "") or ""),
            major=str(d.get("major", "") or ""),
            phone=str(d.get("phone", "") or ""),
            github_url=str(d.get("github_url", "") or ""),
            linkedin_url=str(d.get("linkedin_url", "") or ""),
        )


def load_profile() -> Profile:
    p = profile_path()
    if not p.exists():
        return Profile()
    try:
        return Profile.from_dict(json.loads(p.read_text(encoding="utf-8")))
    except Exception:
        return Profile()


def save_profile(profile: Profile) -> Path:
    p = profile_path()
    p.write_text(json.dumps(profile.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def extract_text_from_pdf(pdf_path: str | Path) -> str:
    """Best-effort PDF -> text. Returns '' if pypdf missing/unreadable."""
    try:
        from pypdf import PdfReader
    except Exception:
        try:
            from PyPDF2 import PdfReader  # fallback
        except Exception:
            return ""
    try:
        reader = PdfReader(str(pdf_path))
        parts = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(parts).strip()[:20000]
    except Exception:
        return ""


def naive_skills_from_text(text: str) -> list[str]:
    """Offline keyword scan so onboarding works without API keys."""
    known = [
        "python",
        "java",
        "c++",
        "c",
        "javascript",
        "typescript",
        "go",
        "rust",
        "pytorch",
        "tensorflow",
        "scikit-learn",
        "pandas",
        "numpy",
        "langchain",
        "langgraph",
        "llm",
        "nlp",
        "computer vision",
        "opencv",
        "docker",
        "kubernetes",
        "git",
        "linux",
        "sql",
        "mongodb",
        "react",
        "fastapi",
        "flask",
        "aws",
        "gcp",
        "azure",
        "verilog",
        "rtl",
        "cuda",
        "embedded",
        "arduino",
        "raspberry pi",
    ]
    low = text.lower()
    found: set[str] = set()
    for k in known:
        if k == "c++":
            if "c++" in low:
                found.add(k)
        elif len(k) <= 3:
            # short tokens ("c", "go", "sql", ...) must match whole words,
            # otherwise every resume matches them as substrings
            if re.search(r"\b" + re.escape(k) + r"\b", low):
                found.add(k)
        elif k in low:
            found.add(k)
    return sorted(found)[:30]
