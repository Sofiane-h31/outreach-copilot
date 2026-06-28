# Running the AI brain fully locally (free, GPU)

The pipeline is provider-agnostic: the same code runs against paid OpenAI or a free,
local stack. This guide is the local path — ideal for a GPU box (e.g. an L40S).

Local stack:
- **Chat LLM** → [Ollama](https://ollama.com) (or vLLM), exposing an OpenAI-compatible API.
- **Embeddings** → local `sentence-transformers` via `langchain-huggingface` (runs on CUDA).
- **Vector store** → Qdrant **embedded on-disk** (`QDRANT_PATH`), no server / no Docker.

Nothing leaves the machine and there is no API bill.

## 1. Python deps

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-local.txt
# For GPU torch, install the CUDA build first (see https://pytorch.org), e.g.:
#   pip install torch --index-url https://download.pytorch.org/whl/cu124
```

## 2. Start the chat model (Ollama)

```bash
# Install Ollama (https://ollama.com/download), then:
ollama serve &                     # serves an OpenAI-compatible API on :11434
ollama pull qwen2.5:7b-instruct    # an L40S (48 GB) can run much larger, e.g. qwen2.5:32b-instruct
```

vLLM alternative: `vllm serve Qwen/Qwen2.5-7B-Instruct --port 8000` → set `LLM_BASE_URL=http://localhost:8000/v1`.

## 3. Configure `.env`

```ini
LLM_API_KEY=local
LLM_MODEL=qwen2.5:7b-instruct
LLM_BASE_URL=http://localhost:11434/v1
STRUCTURED_OUTPUT_METHOD=function_calling

EMBEDDING_PROVIDER=huggingface
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5

QDRANT_PATH=.qdrant_local
```

The first embedding call downloads the HF model once (cached afterwards).

## 4. Run the smoke test

```bash
python scripts/smoke_test.py
```

Expected: it prints the lead, `enrich()`, `score_lead()`, the number of indexed
chunks, and finally a real generated outreach email.

## Notes / troubleshooting

- **`with_structured_output`**: local models are less reliable at strict JSON than
  OpenAI. `STRUCTURED_OUTPUT_METHOD=function_calling` is the most robust; if a model
  lacks tool support, try `json_mode`. Pick an instruct model that supports tools
  (qwen2.5-instruct, llama3.1-instruct).
- **Embedded Qdrant lock**: `ingest()` releases its on-disk client so `retrieve()`
  can reopen the same folder. Don't point a running agent and the smoke test at the
  same `QDRANT_PATH` at once.
- **Switch back to OpenAI**: empty `LLM_BASE_URL`, `EMBEDDING_PROVIDER=openai`, and a
  funded `LLM_API_KEY` — no code change.
