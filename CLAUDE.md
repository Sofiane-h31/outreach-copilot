# Instructions.md

Guidance for working in this repository.

## What this is

**Outreach Copilot** — a portfolio project demonstrating a production-ready AI
automation pipeline. A lead comes in (CSV / form / API); the pipeline enriches it,
scores it against an Ideal Customer Profile (ICP), retrieves selling points via RAG,
drafts a personalized outreach email, and routes it to Slack for **human approval**
before anything is sent.

This is a public GitHub repo: **all human-readable content is in English.**

## Architecture

Core principle: **n8n orchestrates, Python reasons.** No-code (n8n) handles triggers,
branching, scheduling and retries. All AI logic lives in a testable, versionable
Python service exposed as an API (FastAPI). n8n calls that API over HTTP.

```
Lead sources → Enrichment → ICP scoring → [reject → archive]
                                 │ qualify
                                 ▼
   RAG personalization → Outreach drafting → Slack approval → Send & follow-up
```

| Layer | Tool | Role |
|-------|------|------|
| Orchestration | n8n (self-hosted) | triggers, branching, retries, scheduling |
| AI brain | Python (FastAPI + LangChain) | scoring, RAG, drafting, structured outputs |
| Memory | Qdrant | vectorized knowledge base for RAG |
| Validation | Slack | approve / edit before sending |
| Actions | Gmail / CRM | sending, logging, follow-ups |

### Code map (`agent/`)
- `api.py` — FastAPI app; the endpoints n8n calls: `/health`, `/enrich`, `/score`,
  `/outreach`, `/followup`, `/ingest`.
- `schemas.py` — Pydantic models = the n8n↔Python contract: `Lead` → `EnrichedLead`
  → `ScoredLead`, plus `Draft`. Input models normalize messy inbound data.
- `config.py` — all settings read from env / `.env` via `pydantic-settings`
  (`get_settings()` is `lru_cache`d). No secrets hard-coded.
- `llm.py` — provider-agnostic chat-client builder (`build_chat_llm`). `ChatOpenAI`
  pointed at OpenAI or any OpenAI-compatible local server via `LLM_BASE_URL` (Ollama,
  vLLM). See `docs/running-locally.md` for the free GPU stack.
- `enrich.py` — Phase 2. Completes a lead from its domain via dependency-free
  homepage scraping (stdlib only, injectable `fetch_html`); never crashes on missing
  data or network errors.
- `scoring.py` — Phase 3 ⭐. LangChain agent scores a lead /100 vs the ICP.
- `rag.py` — Phase 4 ⭐. `ingest()` indexes the knowledge base into Qdrant;
  `retrieve()` returns the top passages for a lead.
- `personalize.py` — Phase 5. Drafts subject + body from the lead + RAG passages;
  `write_followup()` (Phase 8) drafts a no-reply nudge from the lead + previous email.
- `prompts/*.md` — versioned LLM prompts (`scoring.md`, `outreach.md`), editable
  without touching code.
- `data/knowledge_base/*.md` — RAG source content.
- `n8n/workflow.example.json` — importable n8n workflow skeleton.

## Build order (from ROADMAP.md)

Build in order; each phase is self-contained and demoable.

0. **Foundations** — `docker compose up` runs n8n + Qdrant + agent; `/health` responds.
1. **Schemas & contracts** — Pydantic models in `agent/schemas.py`. Do first;
   everything plugs into it. *(done)*
2. **Enrichment** — `agent/enrich.py`: complete a lead from its domain (homepage
   scraping). *(done)*
3. **ICP scoring** ⭐ — `agent/scoring.py`: structured output, returns
   `score` / `reason` / `decision`. *(done)*
4. **RAG** ⭐ — ingest the knowledge base into Qdrant; retrieve relevant passages.
   *(done; relevance still to verify against a live Qdrant)*
5. **Outreach drafting** — `agent/personalize.py`: subject + body; anti-spam constraints.
   *(done)*
6. **n8n orchestration** — trigger → HTTP calls → branch on `decision`; error/dead-letter.
   *(workflow wired in `n8n/workflow.example.json`; needs a live n8n to run)*
7. **Human-in-the-loop** ⭐ — Slack Approve / Edit / Reject; approve → Gmail, edit →
   loops back to Draft outreach, reject → no-op. *(wired; needs Slack/Gmail creds)*
8. **Sending, logging & follow-ups** — Gmail/SMTP, per-lead log, scheduled follow-ups
   via `/followup` + a Schedule-trigger sub-flow. *(wired; needs a live n8n + creds)*
9. **Portfolio polish** — demo GIF, rendered diagram, screenshots, clean-machine run.

## Key conventions

- **Structured output required.** Scoring/drafting use LangChain `with_structured_output`
  so n8n routes on guaranteed JSON, never free-text parsing.
- **The qualify/reject decision is computed in code, not by the LLM** — derived from
  `ICP_QUALIFY_THRESHOLD` (`score >= threshold`). Auditable and tunable via one setting.
- **Prompts live as versioned files** in `agent/prompts/`. Iterate on wording without
  touching code or redeploying.
- **Config via env only.** Add settings to `Settings` in `config.py`; read through
  `get_settings()`. Never hard-code keys.
- **Human-in-the-loop by default.** Nothing is sent without Slack approval.
- **Heavy deps are imported lazily.** LangChain is imported inside functions
  (e.g. `scoring._build_chain`) so modules and pure logic import/test without the
  full LLM stack installed.
- **Testability via injection.** External dependencies are injectable so tests run
  offline — no API key, no network: `score_lead(lead, chain=...)`,
  `write_outreach(lead, chain=..., passages=...)`, `enrich(lead, fetch_html=...)`.
  Mirror this for any new step that calls an LLM, a vector store, or the network.

## Development

```bash
pip install -r requirements.txt   # full stack (FastAPI, LangChain, Qdrant client…)
pytest                            # tests run offline (LLM calls are injected/mocked)
uvicorn agent.api:app --reload --port 8000   # API + docs at /docs
docker compose up -d              # n8n (5678) + Qdrant (6333) + agent (8000)
```

Tests must not require network or API keys — keep LLM/vector calls injectable or mocked.

## Conventions for AI logic & prompts

When the work touches LLMs, agents, RAG, or prompt wording, consult the **`claude-api`
skill** for current Claude model IDs, structured-output/tool-use patterns, and pricing
before answering from memory. The LLM client here is provider-agnostic by design
(`config.llm_model` / `llm_api_key`); default to the latest Claude models when wiring a
real provider.
