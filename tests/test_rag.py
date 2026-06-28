"""Tests for the RAG query builder.

Offline: we test the pure `_build_query` helper. `ingest`/`retrieve` need a running
Qdrant and embeddings, so they are exercised in integration, not here.
"""

from agent.rag import _build_query
from agent.schemas import EnrichedLead


def test_build_query_uses_lead_context():
    lead = EnrichedLead(
        full_name="Jane Doe",
        company="Acme",
        industry="B2B SaaS",
        employee_count=200,
        signals=["hiring", "fundraising"],
    )
    query = _build_query(lead)

    assert "Acme" in query
    assert "B2B SaaS" in query
    assert "200 employees" in query
    assert "hiring, fundraising" in query


def test_build_query_handles_missing_fields():
    lead = EnrichedLead(full_name="John Roe", company="Tiny LLC")
    query = _build_query(lead)

    assert "unknown industry" in query
    assert "? employees" in query
    assert "Signals: none" in query
