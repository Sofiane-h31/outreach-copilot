"""Shared data models.

These schemas are the contract between n8n (orchestration) and the agent service (AI).
n8n sends `Lead`s, gets back `ScoredLead`s and then `Draft`s. By defining these
structures first, every module knows exactly what it receives and returns.

Inbound data from n8n is often messy (trailing spaces, empty strings, full URLs in a
"domain" field), so the input models normalize lightly on the way in: blank optional
strings become ``None``, emails are lowercased, and domains are reduced to a bare host.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Lead(BaseModel):
    """An incoming lead, before any processing."""

    # str_strip_whitespace: n8n/CSV inputs frequently carry padding; strip it everywhere.
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "full_name": "Jane Doe",
                "email": "jane@acme.com",
                "company": "Acme",
                "domain": "acme.com",
                "title": "VP Sales",
                "source": "csv",
            }
        },
    )

    full_name: str
    email: Optional[str] = None
    company: str
    domain: Optional[str] = Field(None, description="Company domain, e.g. acme.com")
    title: Optional[str] = Field(None, description="Role / job title")
    source: str = Field("manual", description="csv | form | api | ...")

    @field_validator("email", "domain", "title", mode="before")
    @classmethod
    def _blank_to_none(cls, v: object) -> object:
        """Treat empty / whitespace-only optional strings as missing."""
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, v: Optional[str]) -> Optional[str]:
        return v.lower() if v else v

    @field_validator("domain")
    @classmethod
    def _normalize_domain(cls, v: Optional[str]) -> Optional[str]:
        """Reduce a domain to a bare host: drop scheme, ``www.``, path and trailing slash."""
        if not v:
            return v
        host = v.lower().strip()
        host = host.removeprefix("https://").removeprefix("http://")
        host = host.removeprefix("www.")
        host = host.split("/", 1)[0]  # drop any path
        return host or None


class EnrichedLead(Lead):
    """Lead completed by the enrichment step."""

    industry: Optional[str] = None
    employee_count: Optional[int] = None
    tech_stack: list[str] = Field(default_factory=list)
    signals: list[str] = Field(
        default_factory=list,
        description="Recent signals: fundraising, hiring, product launch...",
    )


class Decision(str, Enum):
    QUALIFY = "qualify"
    REJECT = "reject"


class ScoredLead(EnrichedLead):
    """Lead qualified by the scoring agent."""

    score: int = Field(..., ge=0, le=100, description="Fit with the ICP, out of 100")
    reason: str = Field(..., description="Short, concrete justification of the score")
    decision: Decision


class Draft(BaseModel):
    """Outreach email draft, ready for human validation."""

    subject: str
    body: str
    sources: list[str] = Field(
        default_factory=list,
        description="Knowledge base passages used (RAG traceability)",
    )


class FollowupRequest(BaseModel):
    """Input for `/followup`: the qualified lead plus the email already sent."""

    lead: ScoredLead
    previous: Draft
