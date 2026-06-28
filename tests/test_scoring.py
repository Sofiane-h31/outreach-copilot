"""Tests for the ICP scoring agent.

These run fully offline: the LLM chain is injected (a fake), so no langchain,
no API key and no network are needed. We test the decision logic and the wiring
from raw LLM output to a `ScoredLead`.
"""

from agent import scoring
from agent.config import Settings
from agent.schemas import Decision, EnrichedLead
from agent.scoring import _ScoreOnly, _decide, score_lead


class _FakeChain:
    """Stand-in for the LangChain chain: records the payload, returns a fixed score."""

    def __init__(self, score: int, reason: str = "fixture reason"):
        self._result = _ScoreOnly(score=score, reason=reason)
        self.received: dict | None = None

    def invoke(self, payload: dict) -> _ScoreOnly:
        self.received = payload
        return self._result


def _use_threshold(monkeypatch, value: int) -> None:
    """Pin the qualify threshold regardless of the local environment / .env."""
    monkeypatch.setattr(
        scoring,
        "get_settings",
        lambda: Settings(icp_qualify_threshold=value, llm_api_key="test"),
    )


def test_decide_boundary():
    # The decision is `score >= threshold`, so the threshold itself qualifies.
    assert _decide(60, 60) == Decision.QUALIFY
    assert _decide(59, 60) == Decision.REJECT
    assert _decide(100, 60) == Decision.QUALIFY
    assert _decide(0, 60) == Decision.REJECT


def test_score_lead_qualifies(monkeypatch):
    _use_threshold(monkeypatch, 60)
    lead = EnrichedLead(
        full_name="Jane Doe",
        company="Acme",
        industry="B2B SaaS",
        employee_count=120,
        signals=["Sales hiring in progress"],
    )
    chain = _FakeChain(score=82, reason="B2B SaaS, 120 employees, hiring.")

    out = score_lead(lead, chain=chain)

    assert out.score == 82
    assert out.decision == Decision.QUALIFY
    assert out.reason == "B2B SaaS, 120 employees, hiring."
    # Original lead fields are preserved on the ScoredLead.
    assert out.company == "Acme"
    assert out.employee_count == 120
    # The lead was serialized and handed to the chain.
    assert chain.received is not None and "Jane Doe" in chain.received["lead"]


def test_score_lead_rejects_below_threshold(monkeypatch):
    _use_threshold(monkeypatch, 60)
    lead = EnrichedLead(full_name="John Roe", company="Tiny LLC")
    chain = _FakeChain(score=30)

    out = score_lead(lead, chain=chain)

    assert out.score == 30
    assert out.decision == Decision.REJECT
