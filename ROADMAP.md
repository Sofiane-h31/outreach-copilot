# Roadmap — building Outreach Copilot step by step

Each step is self-contained and demoable. Build in order: at the end of every
phase you have something running that you can demo / capture as a GIF.

## Phase 0 — Foundations (½ day)
- [x] Repo structure
- [ ] `docker compose up` starts n8n + Qdrant + the agent service
- [x] `/health` responds on the agent service
- [x] Environment variables wired up (`.env`)

## Phase 1 — Schemas & contracts (½ day)
- [x] Define the Pydantic models (`agent/schemas.py`): `Lead`, `ScoredLead`, `Draft`
- [x] This is the contract between n8n and the Python service. Do this first:
      everything else plugs into it.

## Phase 2 — Enrichment (1 day)
- [x] `agent/enrich.py`: complete a lead from a domain
      (company size, industry, tech stack, recent signals)
- [x] Source of your choice: an API (Apollo, Clearbit…) **or** light website scraping
- [x] Handle incomplete leads gracefully (missing fields ≠ crash)

## Phase 3 — ICP scoring (1 day) ⭐ centerpiece
- [x] `agent/scoring.py`: a LangChain agent that scores the lead /100 vs an ICP
- [x] **Structured output required** (`with_structured_output`) → reliable JSON
- [x] Return `score`, `reason`, `decision` (qualify / reject)
- [x] The prompt lives in `agent/prompts/scoring.md` (versioned, editable without touching the code)

## Phase 4 — RAG (1–2 days) ⭐ centerpiece
- [x] Ingestion: chunk the knowledge base (`data/knowledge_base/`) and index it in Qdrant
- [x] `agent/rag.py`: retrieve the 3–4 most relevant passages for this lead
- [ ] Test relevance: a query like "HR SaaS, 200 employees" should bring back
      the right case study (needs a running Qdrant)

## Phase 5 — Outreach drafting (1 day)
- [x] `agent/personalize.py`: generate subject + body from the lead + RAG passages
- [x] The prompt lives in `agent/prompts/outreach.md`
- [x] Anti-spam constraints: short, a single CTA, human tone

## Phase 6 — n8n orchestration (1–2 days)
- [x] Workflow: trigger → HTTP calls to the agent service → branch on `decision`
- [ ] Wire up the error layer: retry + error node (dead-letter)
- [x] Export the workflow to `n8n/workflow.example.json`

## Phase 7 — Human-in-the-loop (1 day) ⭐ what sets you apart
- [x] The draft goes to Slack with **Approve / Edit / Reject** buttons
- [x] On approval → Gmail send + log
- [x] On edit → send back for adjustment (loops back to Draft outreach)

## Phase 8 — Sending, logging & follow-ups (1 day)
- [x] Send via Gmail (or SMTP)
- [x] Log every processed lead (Google Sheet / Postgres)
- [x] Scheduled follow-up sequence (n8n cron) if no reply within X days
      (`/followup` endpoint + Schedule trigger sub-flow)

## Phase 9 — Portfolio polish (1 day)
- [ ] Demo GIF in the README (from lead import to Slack validation)
- [ ] Rendered architecture diagram in `docs/`
- [ ] Screenshots of the results (generated emails, scoring)
- [ ] `docker compose up` works on a clean machine (the ultimate test)

---

**Upwork demo tip**: record a 20s GIF showing a raw lead → the personalized email
appearing in Slack for validation. That GIF is what sells, not the code.
