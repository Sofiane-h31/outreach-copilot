# Architecture

## Guiding principle

n8n **orchestrates**, Python **reasons**. No-code (n8n) handles what it does best —
triggers, branching, scheduling, retries. All the AI logic (scoring, RAG, drafting)
lives in a Python service exposed as an API, so it's testable and versionable.

This is the choice that separates a professional deliverable from a pile of tutorials:
we don't put complex business logic into no-code nodes where it becomes impossible to test.

## Flow

```mermaid
flowchart TD
    A[Lead sources<br/>CSV · form · API] --> B[Enrichment<br/>company data + scraping]
    B --> C{ICP scoring<br/>LangChain agent}
    C -->|score &lt; threshold| X[Archive]
    C -->|qualified| D[RAG personalization<br/>Qdrant]
    D --> E[Outreach drafting<br/>email + subject]
    E --> F[Human validation<br/>Slack: approve / edit]
    F -->|approved| G[Send & follow-up<br/>Gmail + CRM + follow-ups]
    F -->|needs revision| E
```

## Responsibilities by layer

### Orchestration — n8n
- Receives leads (webhook, import, cron)
- Calls the agent service step by step over HTTP
- Routes on the `decision` field returned by scoring
- Handles retries and an error node (dead-letter for replay)

### AI brain — Python service (FastAPI + LangChain)
- `/enrich`   → completes the lead
- `/score`    → qualifies + justifies (structured output)
- `/outreach` → drafts the email from the lead + RAG
- `/ingest`   → reindexes the knowledge base

### Memory — Qdrant
Vectorized knowledge base (case studies, talking points). Queried on every
draft to ground the email in real facts.

### Validation — Slack
The draft goes out with Approve / Edit / Reject buttons. Nothing is sent without
human intervention — that's the guarantee clients are looking for.

### Actions — Gmail / CRM
Sending, logging of every processed lead, scheduled follow-up sequence.

## Notable technical decisions

1. **Structured output (`with_structured_output`)** rather than free-text parsing:
   scoring returns guaranteed JSON, and n8n routes without breaking.
2. **The qualify/reject decision is computed in code**, not by the LLM: auditable and
   adjustable via a single parameter (`ICP_QUALIFY_THRESHOLD`).
3. **Prompts versioned as files** (`agent/prompts/`): we iterate on the wording
   without touching the code or redeploying.
4. **Human-in-the-loop by default**: the marginal cost of bad outreach
   (domain reputation) justifies a human in the loop.
