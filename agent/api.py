"""API service — this is what n8n calls.

Each AI step is exposed as an endpoint. n8n orchestrates the calls and the
branching; all the reasoning logic stays here, in Python, testable.

Run :  uvicorn agent.api:app --reload --port 8000
Docs:  http://localhost:8000/docs
"""

from __future__ import annotations

from fastapi import FastAPI

from agent.enrich import enrich
from agent.personalize import write_followup, write_outreach
from agent.rag import ingest
from agent.scoring import score_lead
from agent.schemas import Draft, EnrichedLead, FollowupRequest, Lead, ScoredLead

app = FastAPI(title="Outreach Copilot — Agent", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/enrich", response_model=EnrichedLead)
def enrich_endpoint(lead: Lead) -> EnrichedLead:
    return enrich(lead)


@app.post("/score", response_model=ScoredLead)
def score_endpoint(lead: EnrichedLead) -> ScoredLead:
    return score_lead(lead)


@app.post("/outreach", response_model=Draft)
def outreach_endpoint(lead: ScoredLead) -> Draft:
    return write_outreach(lead)


@app.post("/followup", response_model=Draft)
def followup_endpoint(req: FollowupRequest) -> Draft:
    """Draft a follow-up for a qualified lead that did not reply to the first email."""
    return write_followup(req.lead, req.previous)


@app.post("/ingest")
def ingest_endpoint() -> dict:
    """Reindex the knowledge base into the vector store."""
    count = ingest()
    return {"indexed_chunks": count}
