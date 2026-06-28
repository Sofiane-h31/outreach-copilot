"""Centralized configuration, read from the environment (.env).

We keep all config in one place so that no key is ever hard-coded in the
source — the good practice expected of a professional deliverable.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- LLM ---
    # Provider-agnostic: ChatOpenAI talks to any OpenAI-compatible endpoint.
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.3
    # Blank = real OpenAI. Point at a local OpenAI-compatible server for a free run
    # (Ollama: http://localhost:11434/v1 · vLLM: http://localhost:8000/v1).
    llm_base_url: str = ""
    # Optional method for with_structured_output: "" (default), "function_calling"
    # or "json_mode". Local models usually need "function_calling".
    structured_output_method: str = ""

    # --- Vector store (Qdrant) ---
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "knowledge_base"
    # Embeddings: "openai" (API or OpenAI-compatible) or "huggingface" (local
    # sentence-transformers — runs on GPU, fully free). For huggingface, set
    # embedding_model to a HF model id, e.g. BAAI/bge-small-en-v1.5.
    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"
    # OpenAI-compatible embeddings endpoint (falls back to llm_base_url if empty).
    embedding_base_url: str = ""
    # Local on-disk Qdrant (embedded, no server). If set, it takes precedence over
    # qdrant_url — handy for dev / smoke tests on a machine without Docker.
    qdrant_path: str = ""

    # --- ICP (ideal customer profile) ---
    icp_qualify_threshold: int = 60

    # --- Integrations ---
    slack_webhook_url: str = ""
    enrichment_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
