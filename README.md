# RAG Query Service — Project Template

A production-ready template for building a Retrieval-Augmented Generation (RAG) service in Python with:

* **Ingestion pipeline** (load → normalize → chunk → embed → index)
* **LangGraph** orchestration (scope detection → retrieve → generate → cite → guardrails)
* **FastAPI** endpoint to query the RAG from other services
* **Docker** packaging and optional `docker-compose`
* **5-second SLA** target, out-of-scope handling, and source citations

> This is a **generic schema/template**. It ships with two sample “domains” (`domain_a`, `domain_b`). Rename or extend as needed.

---

## Features

* **Domain-aware gating**: route queries to a domain or reply out-of-scope.
* **Deterministic citations**: every answer includes references (URL/title/chunk id/score).
* **Tight latency budget**: end-to-end target ≤ **5 s** with timeouts and short-circuiting.
* **Clean separation of concerns**: ingestion, retrieval, generation, citations, API.
* **Pluggable vector store**: FAISS by default; alternative store adapter included.
* **Observability**: structured JSON logs, optional tracing hooks.
* **Tested**: unit tests for scope detection, retrieval, generation, and API SLA.

---

## Architecture

```
User → FastAPI (/rag/query)
          │
          ▼
     LangGraph
   ┌──────────────────────────────────────────────────────────┐
   │ 1) classify_scope  → decide domain or out-of-scope       │
   │ 2) retrieve        → vector search (top-k, filters)      │
   │ 3) generate        → LLM uses retrieved chunks            │
   │ 4) cite            → attach normalized references         │
   │ 5) guardrails      → SLA/length/out-of-scope validation   │
   └──────────────────────────────────────────────────────────┘
          │
          ▼
     JSON response with answer + citations + domain + timings
```

---

## Project Layout

```
rag-template/
├─ requirements.txt
├─ requirements-dev.txt            # optional
├─ README.md
├─ .env.example
├─ Makefile
├─ docker/
│  ├─ Dockerfile
│  └─ docker-compose.yml
├─ scripts/
│  ├─ ingest.py                    # CLI: load→chunk→embed→index
│  ├─ run_api.py                   # uvicorn launcher with sane defaults
│  ├─ build_graph.py               # validate/visualize graph
│  └─ bench_latency.py             # p50/p95 latency micro-bench
└─ src/
   └─ rag_service/
      ├─ config.py                 # Pydantic settings (models, k, timeouts, paths)
      ├─ constants.py
      ├─ exceptions.py
      ├─ logging.py                # JSON logging config
      ├─ schemas.py                # Pydantic API contracts
      ├─ utils/                    # timing, text, urls, ids
      ├─ clients/                  # openai client, tracing hooks
      ├─ ingestion/                # loaders, normalizers, chunkers, embedder, indexer, pipeline
      ├─ retrieval/                # retriever, (optional) reranker, stores (faiss/chroma)
      ├─ classifiers/              # scope rules + embedding gate
      ├─ citations/                # builder + formatter
      ├─ graph/                    # state + nodes + builder
      ├─ api/                      # FastAPI app/server/controllers/deps/rate_limit/validators
      ├─ cache/                    # short-lived LRU cache
      ├─ evaluation/               # metrics + sample datasets
      ├─ data/                     # seeds/domain_a + domain_b docs (placeholders)
      ├─ storage/indices/          # persisted vector indices per domain
      └─ tests/                    # pytest suite (incl. SLA check)
```

---

## Requirements

* Python **3.11+**
* `pip`, `virtualenv` (for local)
* Docker 24+ (for containerized workflow)
* An LLM + embeddings provider (example configs target **OpenAI**)
* Linux/macOS/WSL recommended

---

## Setup (Local)

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment:

```bash
cp .env.example .env
# edit .env with your keys and choices
```

**Minimal `.env` keys:**

```
OPENAI_API_KEY=your_key
OPENAI_MODEL_CHAT=gpt-4o-mini          # or any chat-capable model you prefer
OPENAI_MODEL_EMBED=text-embedding-3-small
INDEX_DIR=src/rag_service/storage/indices
RETRIEVAL_K=4
SLA_SECONDS=5.0
API_HOST=0.0.0.0
API_PORT=8082
```

---

## Ingestion

The ingestion pipeline converts raw sources into chunked, embedded documents stored per domain.

Example CLI usage:

```bash
# Domain A (rename as needed)
python -m scripts.ingest \
  --domain domain_a \
  --input-path ./src/rag_service/data/seeds/domain_a \
  --index-dir ./src/rag_service/storage/indices/domain_a

# Domain B
python -m scripts.ingest \
  --domain domain_b \
  --input-path ./src/rag_service/data/seeds/domain_b \
  --index-dir ./src/rag_service/storage/indices/domain_b
```

Supported inputs (out-of-the-box): `.md`, `.txt`, `.html`, URLs, and simple PDFs.
You can plug additional loaders in `ingestion/loaders.py`.

**Tips to stay under 5 s:**

* Pre-ingest and persist indices (no embedding at query time).
* Keep `k` modest (3-6).
* Avoid heavy re-rankers by default; enable only if needed.

---

## Run the API

### Local (uvicorn)

```bash
python -m scripts.run_api
# or
uvicorn rag_service.api.server:app --host 0.0.0.0 --port 8082 --workers 2 --timeout-keep-alive 5
```

### Docker

```bash
# Build
docker build -t rag-template -f docker/Dockerfile .

# Run
docker run --rm -p 8082:8082 --env-file .env \
  -v $(pwd)/src/rag_service/storage/indices:/app/src/rag_service/storage/indices \
  rag-template
```

### docker-compose

```bash
docker compose -f docker/docker-compose.yml up --build
```

---

## API

### Health

```
GET /healthz  → 200 {"status":"ok","uptime_s":...}
```

### Query RAG

```
POST /rag/query
Content-Type: application/json
```

**Request schema** (`schemas.QueryRequest`):

```json
{
  "query": "How do invoices work for contractors?",
  "trace": false
}
```

**Response schema** (`schemas.QueryResponse`):

```json
{
  "answer": "Invoices for contractors typically include ...",
  "domain": "domain_b",
  "out_of_scope": false,
  "citations": [
    {
      "doc_id": "domain_b/abc123#c5",
      "title": "Contractor Invoicing Handbook",
      "url": "https://example.com/handbook",
      "score": 0.83,
      "span": {"start": 120, "end": 240}
    }
  ],
  "latency_ms": 1420,
  "tokens": {"prompt": 850, "completion": 210}
}
```

**Out-of-scope example:**

```json
{
  "answer": "I don't have information on this topic.",
  "domain": null,
  "out_of_scope": true,
  "citations": [],
  "latency_ms": 210,
  "tokens": {"prompt": 30, "completion": 13}
}
```

---

## Domain Gating (Scope Detection)

Two complementary gates:

1. **Rule-based** (`classifiers/scope_rules.py`): lightweight keyword/regex checks.
2. **Embedding gate** (`classifiers/scope_embed.py`): compare query to domain centroids.

If **both** disagree or confidence is low → default to **out-of-scope** (fast fail).
To add a new domain, create a seed folder and register it in `config.py`.

---

## Citations

* Built from retrieved chunks (`citations/builder.py`) and normalized (`citations/formatter.py`).
* Each citation carries: `url`, `title`, `doc_id`, similarity `score`, and optional `span`.
* Generation node is instructed to **refer to citations explicitly** (never fabricate links).

---

## Performance & Reliability

* **SLA guard**: global timeout (default **5 s**) enforced in the graph and API layer.
* **Retries**: short, jittered retries for transient network issues (OpenAI client).
* **Caching**: optional LRU cache for repeated identical queries (<60s).
* **Rate limiting**: per-IP/key limiter to prevent saturation spikes.
* **Model sizing**: use a **small, fast** chat model for latency; keep `max_tokens` low.
* **Chunking**: tune size/overlap to fit prompt budget while preserving coherence.

---

## Observability

* **Structured logs** (JSON) with per-node timings and token counts.
* Hooks for **LangSmith / OpenTelemetry** in `clients/tracer.py`.
* `/metrics` endpoint (optional) if you enable a Prometheus middleware.

---

## Testing

```bash
pytest -q
pytest -q -k test_api               # API contract & out-of-scope tests
python -m scripts.bench_latency     # quick p50/p95 check on /rag/query
```

The test suite includes:

* Domain/out-of-scope classification
* Retrieval correctness (top-k, filters)
* Generation contract (citations present, no empty answers)
* API SLA (rejects/flags slow paths)

---

## Extending the Template

* **Add a domain**: create `data/seeds/<your_domain>` → run `scripts/ingest.py`.
* **Swap vector store**: implement `retrieval/stores/base.py` interface.
* **Change LLM/embeddings**: update `config.py` and `clients/openai_client.py`.
* **Custom guardrails**: extend `graph/nodes/guardrails.py` (e.g., forbidden topics).
* **New loaders**: add to `ingestion/loaders.py` (e.g., Confluence, Google Docs).

---

## Security

* Keep secrets in `.env` (never commit).
* Consider **CORS** restrictions if exposed publicly.
* Rate limit and request size validation enabled in `api/rate_limit.py` and `api/validators.py`.

---

## Makefile (Convenience)

```bash
make install        # pip install -r requirements.txt
make ingest         # run both domain_a and domain_b ingestions
make run            # start API locally
make test           # pytest
make fmt            # format/lint if configured
```

---

## License

Javier Gil Rodríguez | javiergilrodriguez@icloud.com