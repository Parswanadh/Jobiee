"""Data models for the outreach pipeline. All-str fields for backward Excel compat."""

from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Company:
    """A company targeted for outreach. All fields str for Excel compatibility."""
    name: str = ""
    type: str = ""
    description: str = ""
    website: str = ""
    linkedin_url: str = ""
    location: str = "India"
    ai_tags: str = ""
    email: str = ""
    internship_link: str = ""
    notes: str = ""
    source: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "Company":
        """Build from dict using EXCEL_COLUMNS-compatible keys."""
        return cls(
            name=str(d.get("Company Name", d.get("name", ""))),
            type=str(d.get("Type", d.get("type", ""))),
            description=str(d.get("Description", d.get("description", ""))),
            website=str(d.get("Website", d.get("website", ""))),
            linkedin_url=str(d.get("LinkedIn URL", d.get("linkedin", ""))),
            location=str(d.get("Location", d.get("location", "India"))),
            ai_tags=str(d.get("AI Domain / Tags", d.get("ai_tags", ""))),
            email=str(d.get("Email (if found)", d.get("email", ""))),
            internship_link=str(d.get("Internship / Jobs Link", d.get("internship_link", ""))),
            notes=str(d.get("Notes / Cold Mail Status", d.get("notes", ""))),
            source=str(d.get("Source", d.get("source", ""))),
        )

    def to_dict(self) -> dict:
        """Serialize to EXCEL_COLUMNS-compatible dict."""
        return {
            "Company Name": self.name,
            "Type": self.type,
            "Description": self.description,
            "Website": self.website,
            "LinkedIn URL": self.linkedin_url,
            "Location": self.location,
            "AI Domain / Tags": self.ai_tags,
            "Email (if found)": self.email,
            "Internship / Jobs Link": self.internship_link,
            "Notes / Cold Mail Status": self.notes,
            "Source": self.source,
        }

    def to_db_dict(self) -> dict:
        """Serialize to DB-compatible dict (snake_case keys)."""
        return {
            "name": self.name,
            "type": self.type,
            "description": self.description,
            "website": self.website,
            "linkedin": self.linkedin_url,
            "location": self.location,
            "ai_tags": self.ai_tags,
            "email": self.email,
            "internship_link": self.internship_link,
            "notes": self.notes,
            "source": self.source,
        }


@dataclass
class Dev:
    """A senior developer discovered for networking outreach."""
    full_name: str = ""
    email: str = ""
    company: str = ""
    role: str = ""
    expertise_tags: str = ""
    tier: int = 3
    source: str = ""
    profile_url: str = ""


@dataclass
class Incubator:
    """An incubator / accelerator / resource program."""
    name: str = ""
    type: str = ""
    eligibility: str = ""
    application_url: str = ""
    benefits: str = ""
    deadline: str = ""
    source: str = ""
