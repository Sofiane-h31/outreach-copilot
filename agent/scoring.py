"""ICP scoring — the centerpiece of qualification.

A LangChain agent scores each lead vs an ideal customer profile (ICP) and **explains**
its decision. The key point: we force a structured output (`with_structured_output`)
to get reliable JSON that n8n can route without fragile parsing.

Design notes:
- The LLM only ever produces ``score`` + ``reason``. The qualify/reject ``decision`` is
  computed in code from ``ICP_QUALIFY_THRESHOLD`` — more reliable and auditable.
- LangChain is imported lazily inside ``_build_chain`` so this module (and the pure
  decision logic) can be imported and tested without the heavy LLM stack installed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from agent.config import Settings, get_settings
from agent.llm import build_chat_llm, structured_output_kwargs
from agent.schemas import Decision, EnrichedLead, ScoredLead

_PROMPT_PATH = Path(__file__).parent / "prompts" / "scoring.md"


class _ScoreOnly(BaseModel):
    """What we let the LLM produce: just the score and its justification."""

    score: int = Field(..., ge=0, le=100)
    reason: str


def _build_chain(settings: Settings):
    """Build the prompt | structured-LLM chain. LangChain is imported here lazily."""
    from langchain_core.prompts import ChatPromptTemplate

    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    llm = build_chat_llm(settings, temperature=0)  # scoring = deterministic

    prompt = ChatPromptTemplate.from_messages(
        [("system", system_prompt), ("human", "{lead}")]
    )

    # We let the LLM produce ONLY score + reason; the decision is derived in code.
    structured_llm = llm.with_structured_output(
        _ScoreOnly, **structured_output_kwargs(settings)
    )
    return prompt | structured_llm


def _decide(score: int, threshold: int) -> Decision:
    """Derive the qualify/reject decision from the score (in code, not by the LLM)."""
    return Decision.QUALIFY if score >= threshold else Decision.REJECT


def score_lead(lead: EnrichedLead, chain: Any | None = None) -> ScoredLead:
    """Score a lead and decide qualify/reject based on the configured threshold.

    ``chain`` is injectable so the wiring can be tested without a real LLM call.
    """
    settings = get_settings()
    chain = chain if chain is not None else _build_chain(settings)

    result: _ScoreOnly = chain.invoke({"lead": lead.model_dump_json(indent=2)})

    return ScoredLead(
        **lead.model_dump(),
        score=result.score,
        reason=result.reason,
        decision=_decide(result.score, settings.icp_qualify_threshold),
    )
