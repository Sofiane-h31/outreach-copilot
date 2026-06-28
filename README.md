# Outreach Copilot

> AI automation pipeline: from a raw lead list to a personalized, qualified,
> **human-validated** outreach email — fully orchestrated.

A lead comes in (CSV, form, API). The pipeline enriches it, scores it against an
ideal customer profile (ICP), retrieves the right selling points via **RAG**, drafts
a tailored email, then sends it for human validation in Slack before anything goes out.

Built to demonstrate a **production-ready** AI automation workflow:
orchestration, RAG, structured outputs, integrations, and a human in the loop.

---

## Why this project

Most "lead gen" automations boil down to scraping + an email template.
This one adds the pieces clients actually pay for:

- **Smart qualification** — an agent scores each lead and explains *why*.
- **RAG-powered personalization** — emails draw on a real knowledge base
  (case studies, talking points, FAQ), not a generic `{{firstName}}`.
- **Human-in-the-loop** — nothing goes out without a one-click Slack approval.
- **Observability** — every step is logged, and errors are handled and replayable.

## Architecture

```
Lead sources  →  Enrichment  →  ICP scoring (agent)  →  [ reject → archive ]
                                          │
                                          ▼
        RAG personalization  →  Outreach drafting  →  Slack approval  →  Send & follow-up
```

| Layer | Tool | Role |
|-------|------|------|
| Orchestration | **n8n** (self-hosted) | triggers, branching, retries, scheduling |
| AI brain | **LangChain** (Python service) | scoring, RAG, drafting, structured outputs |
| Memory | **Qdrant** | vectorized knowledge base for RAG |
| Validation | **Slack** | approve / edit before sending |
| Actions | **Gmail / CRM** | sending, logging, follow-ups |

> Architecture choice: n8n orchestrates, but all the AI logic lives in a Python service
> exposed as an API (FastAPI). n8n calls that API. We keep no-code for what it does
> well (the wiring) and code for what demands control (the reasoning).

See [`docs/architecture.md`](docs/architecture.md) for the details.

## Quick start

```bash
git clone <your-repo> && cd outreach-copilot
cp .env.example .env          # fill in your keys
docker compose up -d          # starts n8n + Qdrant + the agent service
```

- Agent (API)  : http://localhost:8000/docs
- n8n          : http://localhost:5678
- Qdrant       : http://localhost:6333/dashboard

Then import `n8n/workflow.example.json` into n8n and connect your credentials.

## Stack

Python 3.11 · LangChain · FastAPI · Qdrant · n8n · Docker · Slack · Gmail

## Status

🚧 Working scaffold — see [`ROADMAP.md`](ROADMAP.md) for the roadmap.

## License

MIT
