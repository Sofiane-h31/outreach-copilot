"""Smoke test for the Python AI brain (no n8n).

Runs the pipeline end to end on a sample lead, calling the real functions in sequence:

    enrich()  ->  score_lead()  ->  ingest()  ->  write_outreach()

and printing each intermediate result, finishing with the generated email.

Requirements:
- `LLM_API_KEY` set in `.env` (used for chat completion AND embeddings).
- A Qdrant: either a server (`QDRANT_URL`) or embedded on-disk (`QDRANT_PATH`).

Run from the repo root:  python scripts/smoke_test.py
"""

from __future__ import annotations

import json
import pathlib
import sys

# Make the repo root importable when run as `python scripts/smoke_test.py`.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agent.config import get_settings
from agent.enrich import enrich
from agent.personalize import write_outreach
from agent.rag import ingest
from agent.schemas import Lead
from agent.scoring import score_lead


def show(title: str, obj: object) -> None:
    print(f"\n{'=' * 72}\n{title}\n{'=' * 72}")
    if hasattr(obj, "model_dump"):
        print(json.dumps(obj.model_dump(), indent=2, ensure_ascii=False))
    else:
        print(obj)


def main() -> int:
    settings = get_settings()

    lead = Lead(
        full_name="Jane Doe",
        email="jane@posthog.com",
        company="PostHog",
        domain="posthog.com",  # a real B2B SaaS homepage, so enrich() has something to scrape
        title="VP Sales",
        source="smoke-test",
    )
    show("0) Input Lead", lead)

    # --- Phase 2: enrichment (no API key needed — stdlib scraping) ---
    enriched = enrich(lead)
    show("1) enrich()", enriched)

    if not settings.llm_api_key:
        print(
            "\n[BLOCKED] LLM_API_KEY is empty in .env.\n"
            "          score_lead(), ingest() and write_outreach() need it "
            "(LLM completion + embeddings).\n"
            "          Add your key to .env and re-run: python scripts/smoke_test.py"
        )
        return 2

    # --- Phase 3: ICP scoring (LLM, structured output) ---
    scored = score_lead(enriched)
    show("2) score_lead()", scored)

    # --- Phase 4: index the knowledge base into Qdrant ---
    chunks = ingest()
    show("3) ingest() — knowledge-base chunks indexed", chunks)

    # --- Phase 5: draft the outreach email (RAG + LLM) ---
    draft = write_outreach(scored)
    show("4) write_outreach() — generated email", draft)

    print("\n" + "-" * 72)
    print("GENERATED EMAIL")
    print("-" * 72)
    print(f"Subject: {draft.subject}\n")
    print(draft.body)
    print(f"\nRAG sources: {draft.sources}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
