"""Tests for outreach drafting.

Offline: both the RAG passages and the LLM chain are injected, so no Qdrant and no
LLM call are needed. We test context/source formatting and the end-to-end wiring.
"""

from agent.personalize import (
    _DraftOut,
    _format_context,
    write_followup,
    write_outreach,
)
from agent.schemas import Decision, Draft, ScoredLead


class _Doc:
    """Minimal stand-in for a langchain Document."""

    def __init__(self, content: str, source: str):
        self.page_content = content
        self.metadata = {"source": source}


class _FakeChain:
    def __init__(self, subject: str, body: str):
        self._out = _DraftOut(subject=subject, body=body)
        self.received: dict | None = None

    def invoke(self, payload: dict) -> _DraftOut:
        self.received = payload
        return self._out


def _scored_lead() -> ScoredLead:
    return ScoredLead(
        full_name="Jane Doe",
        company="Acme",
        industry="B2B SaaS",
        employee_count=120,
        score=82,
        reason="B2B SaaS, 120 employees, hiring.",
        decision=Decision.QUALIFY,
    )


def test_format_context_joins_and_dedupes_sources():
    passages = [
        _Doc("First passage", "b.md"),
        _Doc("Second passage", "a.md"),
        _Doc("Third passage", "a.md"),
    ]
    context, sources = _format_context(passages)

    assert context == "First passage\n\n---\n\nSecond passage\n\n---\n\nThird passage"
    assert sources == ["a.md", "b.md"]  # distinct and sorted


def test_write_outreach_wires_lead_context_and_sources():
    passages = [_Doc("HR SaaS case study", "example.md")]
    chain = _FakeChain(subject="Quick idea for Acme", body="Saw you're hiring...")

    draft = write_outreach(_scored_lead(), chain=chain, passages=passages)

    assert draft.subject == "Quick idea for Acme"
    assert draft.body == "Saw you're hiring..."
    assert draft.sources == ["example.md"]
    # The lead and the RAG context were handed to the chain.
    assert chain.received is not None
    assert "Jane Doe" in chain.received["lead"]
    assert "HR SaaS case study" in chain.received["context"]


def test_write_followup_uses_previous_email():
    passages = [_Doc("HR SaaS case study", "example.md")]
    chain = _FakeChain(subject="Re: Quick idea for Acme", body="Circling back briefly...")
    previous = Draft(
        subject="Quick idea for Acme",
        body="Saw you're hiring...",
        sources=["example.md"],
    )

    draft = write_followup(_scored_lead(), previous, chain=chain, passages=passages)

    assert draft.subject == "Re: Quick idea for Acme"
    assert draft.sources == ["example.md"]
    # The previous email was passed through to the chain.
    assert chain.received is not None
    assert chain.received["previous_subject"] == "Quick idea for Acme"
    assert "Saw you're hiring" in chain.received["previous_body"]
