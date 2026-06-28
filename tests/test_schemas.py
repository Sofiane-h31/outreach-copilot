"""Basic schema tests — show that the repo is tested."""

from agent.schemas import Decision, EnrichedLead, Lead, ScoredLead


def test_lead_minimal():
    lead = Lead(full_name="Jane Doe", company="Acme")
    assert lead.source == "manual"


def test_scored_lead_bounds():
    scored = ScoredLead(
        full_name="Jane Doe",
        company="Acme",
        score=72,
        reason="B2B SaaS, 120 employees, Sales hiring in progress.",
        decision=Decision.QUALIFY,
    )
    assert 0 <= scored.score <= 100
    assert scored.decision == Decision.QUALIFY


def test_enriched_lead_defaults():
    enriched = EnrichedLead(full_name="Jane Doe", company="Acme")
    assert enriched.tech_stack == []
    assert enriched.signals == []


def test_lead_strips_whitespace():
    lead = Lead(full_name="  Jane Doe  ", company="  Acme  ")
    assert lead.full_name == "Jane Doe"
    assert lead.company == "Acme"


def test_lead_normalizes_email_and_domain():
    lead = Lead(
        full_name="Jane Doe",
        company="Acme",
        email="  JANE@ACME.COM ",
        domain="https://www.Acme.com/team",
    )
    assert lead.email == "jane@acme.com"
    assert lead.domain == "acme.com"


def test_lead_blank_optionals_become_none():
    lead = Lead(full_name="Jane Doe", company="Acme", email="", domain="   ", title="")
    assert lead.email is None
    assert lead.domain is None
    assert lead.title is None
