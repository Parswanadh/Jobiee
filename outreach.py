"""Zero-effort outreach email generator. Offline, never sends email.

Renders a cold-outreach subject + body from the stored Profile,
auto-filling every known field and leaving [BRACKET] placeholders
for whatever is still missing.
"""

from __future__ import annotations

import re


def _get(profile, key: str, default: str = "") -> str:
    if isinstance(profile, dict):
        v = profile.get(key, default)
        return str(v) if v not in (None, "") else default
    v = getattr(profile, key, default)
    if v is None:
        return default
    if isinstance(v, list):
        return default  # lists handled separately
    s = str(v)
    return s if s else default


def _get_list(profile, key: str) -> list[str]:
    if isinstance(profile, dict):
        v = profile.get(key, []) or []
        return [str(x) for x in v if str(x).strip()]
    v = getattr(profile, key, []) or []
    return [str(x) for x in v if str(x).strip()]


def render_outreach(profile, company: str, to: str, role: str, jd_text: str = "") -> dict:
    """Render outreach email. Returns {subject, body, placeholders, missing_fields}.

    Every known profile field is auto-filled; unknown ones stay as
    [BRACKET] tokens in the body/subject and are also reported in
    ``placeholders`` / ``missing_fields``.
    """
    company = (company or "").strip()
    to = (to or "").strip()
    role = (role or "").strip()
    jd_text = (jd_text or "").strip()

    # Fall back to profile target role when caller passes empty role.
    if not role:
        roles = _get_list(profile, "target_roles")
        if roles:
            role = roles[0].strip()

    full_name = _get(profile, "full_name")
    email = _get(profile, "email")
    college = _get(profile, "college")
    major = _get(profile, "major")
    phone = _get(profile, "phone")
    github_url = _get(profile, "github_url")
    linkedin_url = _get(profile, "linkedin_url")
    skills = _get_list(profile, "skills")
    projects = _get_list(profile, "projects")

    name_t = full_name or "[Your Name]"
    to_t = to or "[Hiring Team]"
    company_t = company or "[Company]"
    role_t = role or "[Role]"
    college_t = college or "[College]"
    major_t = major or "[Major]"
    email_t = email or "[Email]"
    phone_t = phone or "[Phone]"
    github_t = github_url or "[GitHub]"
    linkedin_t = linkedin_url or "[LinkedIn]"
    skills_t = ", ".join(skills[:10]) if skills else "[Skills]"
    project_t = projects[0] if projects else "[Key Project]"

    subject = f"Application for {role_t} at {company_t} — {name_t}"

    lines: list[str] = []
    lines.append(f"Dear {to_t} at {company_t},")
    lines.append("")
    lines.append(
        f"My name is {name_t}, studying {major_t} at {college_t}. "
        f"I am applying for the {role_t} role at {company_t}."
    )
    lines.append("")
    if jd_text:
        snippet = re.sub(r"\s+", " ", jd_text).strip()[:220]
        lines.append(
            f"I saw your posting calling for {snippet}... "
            f"and my background in {skills_t} looks like a strong fit."
        )
    else:
        lines.append(
            f"I admire your work at {company_t} and my background in {skills_t} "
            f"looks like a strong fit for {role_t}."
        )
    lines.append("")
    lines.append(f"Key project: {project_t}.")
    lines.append("")
    lines.append(f"GitHub: {github_t}")
    lines.append(f"LinkedIn: {linkedin_t}")
    lines.append(f"Contact: {email_t} | {phone_t}")
    lines.append("")
    lines.append(
        f"Would love to discuss how I can contribute to {company_t}. "
        "Happy to share my resume or meet at your convenience."
    )
    lines.append("")
    lines.append("Sincerely,")
    lines.append(f"{name_t}")
    lines.append(f"{email_t} | {phone_t}")
    body = "\n".join(lines)

    placeholders = sorted(set(re.findall(r"\[[^\[\]\n]+\]", subject + "\n" + body)))
    bracket_to_field = {
        "[Your Name]": "full_name",
        "[Hiring Team]": "to",
        "[Company]": "company",
        "[Role]": "role",
        "[College]": "college",
        "[Major]": "major",
        "[Email]": "email",
        "[Phone]": "phone",
        "[GitHub]": "github_url",
        "[LinkedIn]": "linkedin_url",
        "[Skills]": "skills",
        "[Key Project]": "projects",
    }
    missing_fields = sorted({bracket_to_field.get(b, b.strip("[]")) for b in placeholders})
    return {
        "subject": subject,
        "body": body,
        "placeholders": placeholders,
        "missing_fields": missing_fields,
    }
