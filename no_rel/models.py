from pydantic import BaseModel, Field


class SeniorDevMail(BaseModel):
    recipient_name: str
    subject: str = Field(max_length=80)
    body: str = Field(min_length=80, max_length=700)
    projects_matched: list[str] = Field(max_length=2)
    personalization_detail: str


class IncubatorMail(BaseModel):
    recipient_name: str
    subject: str = Field(max_length=80)
    body: str = Field(min_length=80, max_length=700)
    program_name: str


class InternMail(BaseModel):
    recipient_name: str
    subject: str = Field(max_length=80)
    body: str = Field(min_length=80, max_length=700)
    projects_matched: list[str] = Field(max_length=2)


class DevProfile(BaseModel):
    full_name: str
    email: str = ""
    company: str = ""
    role: str = ""
    expertise_tags: str = ""
    tier: int = Field(default=3, ge=1, le=3)
    source: str = ""
    profile_url: str = ""


class IncubatorProfile(BaseModel):
    name: str
    type: str = ""
    eligibility: str = ""
    application_url: str = ""
    benefits: str = ""
    deadline: str = ""
    source: str = ""
