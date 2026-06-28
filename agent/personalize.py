"""Drafting the personalized outreach email (Phase 5).

We combine the qualified lead + the RAG passages to produce a tailored subject and
body. We track the sources used (to verify the RAG is actually contributing).

The anti-spam constraints (short, single CTA, human tone, English) live in the
versioned prompt `prompts/outreach.md`, not in code.

LangChain is imported lazily and both the chain and the RAG passages are injectable,
so the wiring can be tested offline without an LLM call or a running Qdrant.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Sequence

from pydantic import BaseModel

from agent.config import Settings, get_settings
from agent.llm import build_chat_llm, structured_output_kwargs
from agent.rag import retrieve
from agent.schemas import Draft, ScoredLead

if TYPE_CHECKING:
    from langchain_core.documents import Document

_PROMPT_PATH = Path(__file__).parent / "prompts" / "outreach.md"
_FOLLOWUP_PROMPT_PATH = Path(__file__).parent / "prompts" / "followup.md"


class _DraftOut(BaseModel):
    """What we let the LLM produce: just the subject and body."""

    subject: str
    body: str


def _format_context(passages: Sequence["Document"]) -> tuple[str, list[str]]:
    """Join passages into one context blob and collect their distinct sources."""
    context = "\n\n---\n\n".join(p.page_content for p in passages)
    sources = sorted({p.metadata.get("source", "?") for p in passages})
    return context, sources


def _build_chain(settings: Settings):
    """Build the prompt | structured-LLM chain. LangChain is imported here lazily."""
    from langchain_core.prompts import ChatPromptTemplate

    system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")
    llm = build_chat_llm(settings, temperature=settings.llm_temperature)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "LEAD:\n{lead}\n\nCONTEXT (knowledge base):\n{context}"),
        ]
    )
    return prompt | llm.with_structured_output(
        _DraftOut, **structured_output_kwargs(settings)
    )


def write_outreach(
    lead: ScoredLead,
    chain: Any | None = None,
    passages: Optional[Sequence["Document"]] = None,
) -> Draft:
    """Generate a personalized email draft for a qualified lead.

    `chain` and `passages` are injectable so the wiring can be tested without a real
    LLM call or a running vector store.
    """
    settings = get_settings()
    if passages is None:
        passages = retrieve(lead)
    context, sources = _format_context(passages)

    chain = chain if chain is not None else _build_chain(settings)
    out: _DraftOut = chain.invoke(
        {"lead": lead.model_dump_json(indent=2), "context": context}
    )

    return Draft(subject=out.subject, body=out.body, sources=sources)


def _build_followup_chain(settings: Settings):
    """Build the follow-up chain. LangChain is imported here lazily."""
    from langchain_core.prompts import ChatPromptTemplate

    system_prompt = _FOLLOWUP_PROMPT_PATH.read_text(encoding="utf-8")
    llm = build_chat_llm(settings, temperature=settings.llm_temperature)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            (
                "human",
                "LEAD:\n{lead}\n\nPREVIOUS EMAIL:\nSubject: {previous_subject}\n\n"
                "{previous_body}\n\nCONTEXT (knowledge base):\n{context}",
            ),
        ]
    )
    return prompt | llm.with_structured_output(
        _DraftOut, **structured_output_kwargs(settings)
    )


def write_followup(
    lead: ScoredLead,
    previous: Draft,
    chain: Any | None = None,
    passages: Optional[Sequence["Document"]] = None,
) -> Draft:
    """Generate a short follow-up email for a lead that did not reply.

    `chain` and `passages` are injectable so the wiring can be tested without a real
    LLM call or a running vector store.
    """
    settings = get_settings()
    if passages is None:
        passages = retrieve(lead)
    context, sources = _format_context(passages)

    chain = chain if chain is not None else _build_followup_chain(settings)
    out: _DraftOut = chain.invoke(
        {
            "lead": lead.model_dump_json(indent=2),
            "previous_subject": previous.subject,
            "previous_body": previous.body,
            "context": context,
        }
    )

    return Draft(subject=out.subject, body=out.body, sources=sources)
