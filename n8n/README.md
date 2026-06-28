# n8n workflow

`workflow.example.json` is a skeleton to import into n8n
(Menu → Import from File). It wires up the pipeline by calling the agent service.

## Workflow structure

### Main flow (Webhook trigger)

1. **Webhook** — receives the incoming lead (or use a Schedule / Google Sheets node)
2. **HTTP Request → POST /enrich** — enriches the lead
3. **HTTP Request → POST /score** — qualifies the lead
4. **IF `Qualified?`** — `decision == "qualify"` ?
   - no → "Archive (rejected)" node (Google Sheet / no-op)
   - yes → continue
5. **HTTP Request → POST /outreach** — generates the draft
6. **Slack** — sends the draft with Approve / Edit / Reject links (each link hits the
   Wait node's resume URL with `?action=approve|edit|reject`)
7. **Wait for approval** — pauses on a resume webhook until a human clicks (human-in-the-loop)
8. **IF `Approved?`** then **IF `Edit requested?`** — route on `query.action`:
   - `approve` → **Gmail** send → **Google Sheets** log
   - `edit` → loops back to **Draft outreach** for another pass
   - `reject` → "Skip send (rejected)" no-op

### Follow-up flow (Schedule trigger)

A separate cron sub-flow handles Phase 8 follow-ups:

1. **Schedule: follow-up cron** — runs every few days
2. **Google Sheets** — finds leads that were sent but did not reply
3. **HTTP Request → POST /followup** — drafts a short follow-up from the lead + previous email
4. **Gmail** — sends the follow-up

## Wiring up credentials

- HTTP Request → agent service base URL: `http://agent:8000` (inside Docker)
  or `http://host.docker.internal:8000` (agent outside Docker)
- Slack → OAuth or incoming webhook
- Gmail → OAuth2

## Error handling

Enable "Settings → Error Workflow" pointing to a dedicated workflow that logs failures
and lets you replay the lead (dead-letter pattern).
