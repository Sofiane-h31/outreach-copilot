"""Shared LLM client construction (provider-agnostic).

`ChatOpenAI` talks to any OpenAI-compatible endpoint: real OpenAI, or a local server
(Ollama, vLLM, LM Studio…) selected via `LLM_BASE_URL`. This keeps the scoring and
drafting code identical whether you run a paid API or a free local model on a GPU box.

LangChain is imported lazily so importing this module (and the pure logic that depends
on it) never requires the LLM stack to be installed.
"""

from __future__ import annotations

from agent.config import Settings


def build_chat_llm(settings: Settings, temperature: float):
    """Build a chat model pointed at OpenAI or any OpenAI-compatible local server."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=settings.llm_model,
        temperature=temperature,
        # Local servers ignore the key but the client still requires a non-empty value.
        api_key=settings.llm_api_key or "local",
        base_url=settings.llm_base_url or None,
    )


def structured_output_kwargs(settings: Settings) -> dict:
    """Optional `method=` override for `with_structured_output`.

    Real OpenAI works with the library default; local models often need
    `function_calling` (or `json_mode`). Configured via `STRUCTURED_OUTPUT_METHOD`.
    """
    if settings.structured_output_method:
        return {"method": settings.structured_output_method}
    return {}
