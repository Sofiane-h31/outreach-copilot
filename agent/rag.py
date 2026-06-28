"""RAG — retrieves the relevant selling points to personalize the outreach (Phase 4).

Two responsibilities:
  1. `ingest()`   : index the knowledge base into Qdrant (run once / on every update).
  2. `retrieve()` : bring back the most relevant passages for a given lead.

The knowledge base = your case studies, talking points, FAQ, success stories.
It's what turns a generic email into a credible, targeted one.

Qdrant can run either as a server (`QDRANT_URL`) or embedded on-disk (`QDRANT_PATH`,
no server / no Docker). LangChain / Qdrant are imported lazily inside the functions so
this module (and the pure query-building logic) can be imported and tested without the
vector stack installed or a running Qdrant.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from agent.config import Settings, get_settings
from agent.schemas import EnrichedLead

if TYPE_CHECKING:  # import only for type checkers, never at runtime
    from langchain_core.documents import Document

_KB_DIR = Path(__file__).parents[1] / "data" / "knowledge_base"


def _embeddings(settings: Settings):
    if settings.embedding_provider == "huggingface":
        # Local sentence-transformers model — runs on GPU if available, no API needed.
        from langchain_huggingface import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(model_name=settings.embedding_model)

    from langchain_openai import OpenAIEmbeddings

    base_url = settings.embedding_base_url or settings.llm_base_url
    kwargs: dict = {}
    if base_url:
        # Non-OpenAI endpoint: skip the tiktoken context-length check, which only
        # recognizes real OpenAI model names.
        kwargs["check_embedding_ctx_length"] = False
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.llm_api_key or "local",
        base_url=base_url or None,
        **kwargs,
    )


def _location_kwargs(settings: Settings) -> dict:
    """Where Qdrant lives: a local on-disk path (embedded) if `QDRANT_PATH` is set,
    otherwise the Qdrant server URL."""
    if settings.qdrant_path:
        return {"path": settings.qdrant_path}
    return {"url": settings.qdrant_url}


def _build_query(lead: EnrichedLead) -> str:
    """Build the retrieval query from the lead's context (industry, size, signals)."""
    return (
        f"Relevant selling points for {lead.company} "
        f"({lead.industry or 'unknown industry'}, {lead.employee_count or '?'} employees). "
        f"Signals: {', '.join(lead.signals) or 'none'}."
    )


def ingest() -> int:
    """Chunk and index every document in the knowledge base.

    Returns the number of indexed chunks.
    """
    from langchain_core.documents import Document
    from langchain_qdrant import QdrantVectorStore
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    settings = get_settings()
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)

    docs: list[Document] = []
    for path in _KB_DIR.glob("**/*.md"):
        text = path.read_text(encoding="utf-8")
        for chunk in splitter.split_text(text):
            docs.append(Document(page_content=chunk, metadata={"source": path.name}))

    store = QdrantVectorStore.from_documents(
        docs,
        embedding=_embeddings(settings),
        collection_name=settings.qdrant_collection,
        force_recreate=True,
        **_location_kwargs(settings),
    )
    # In embedded mode the client holds a lock on the on-disk folder; release it so a
    # later retrieve() can reopen the same collection. Harmless in server mode.
    client = getattr(store, "client", None)
    if client is not None:
        client.close()
    return len(docs)


def retrieve(lead: EnrichedLead, k: int = 4) -> list["Document"]:
    """Retrieve the k most relevant passages for this lead."""
    from langchain_qdrant import QdrantVectorStore

    settings = get_settings()
    store = QdrantVectorStore.from_existing_collection(
        collection_name=settings.qdrant_collection,
        embedding=_embeddings(settings),
        **_location_kwargs(settings),
    )
    return store.similarity_search(_build_query(lead), k=k)
