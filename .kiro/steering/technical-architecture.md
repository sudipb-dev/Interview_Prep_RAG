# Technical Architecture

## Stack Decisions

| Layer | Technology | Rationale |
|---|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS | Type-safe, fast build, utility-first styling |
| API state | React Query (TanStack Query) | Cache, loading, error states out of the box |
| Backend | Python 3.12+, FastAPI, Pydantic v2, Uvicorn | Async-native, auto-docs, schema validation |
| ORM | SQLAlchemy 2.x (async), Alembic | Type-safe queries, declarative migrations |
| AI orchestration | LangChain | Abstracted LLM/embedding/retrieval chains |
| LLM | OpenAI API (configurable model) | Best-in-class reasoning; model swappable via config |
| Embeddings | text-embedding-3-small | Cost-effective, 1536-dim, good retrieval quality |
| Vector DB | Qdrant | Native hybrid search, metadata filtering, persistent collections |
| Relational DB | PostgreSQL 15+ | Durable metadata, conversations, job tracking |
| Cache / queue | Redis (optional) | Rate limiting, background job coordination |
| Containers | Docker, Docker Compose | Reproducible local and production environment |

## Component Architecture

```
┌─────────────────────────────────────────────────┐
│                  React Frontend                  │
│  ChatInterface | DocumentManager | ConvSidebar  │
└───────────────────────┬─────────────────────────┘
                        │ HTTP / SSE
┌───────────────────────▼─────────────────────────┐
│               FastAPI Backend                   │
│  /api/v1/documents  /api/v1/chat  /api/v1/admin │
└──┬──────────────┬────────────────┬──────────────┘
   │              │                │
┌──▼──────┐ ┌────▼──────┐  ┌──────▼──────┐
│Document │ │  RAG      │  │Conversation │
│Service  │ │Orchestrat.│  │Service      │
└──┬──────┘ └────┬──────┘  └──────┬──────┘
   │              │                │
┌──▼──────────────▼────────────────▼──────┐
│           Repository Layer              │
│  DocumentRepo | ChunkRepo | ConvRepo    │
└──┬─────────────────────────────┬────────┘
   │                             │
┌──▼──────┐              ┌──────▼──────┐
│PostgreSQL│              │   Qdrant   │
└──────────┘              └────────────┘
```

## Document Ingestion Pipeline

The ingestion pipeline is strictly sequential; each stage must succeed before the next begins:

```
Upload → Validate → Checksum → Dedup check → Store file
  → Create DB record → Extract text → Clean → Chunk
  → Embed → Upsert Qdrant → Update status → Return summary
```

Compensation: if embedding or Qdrant upsert fails, the PostgreSQL record is rolled back to `failed` status. Never report `indexed` until both vector persistence and metadata update complete.

## RAG Pipeline

```
User query
  → Validate & normalize
  → Detect language (optional)
  → Embed query (text-embedding-3-small)
  → Hybrid retrieval (dense + BM25 keyword)
  → Reciprocal Rank Fusion merge
  → Metadata filtering (optional)
  → Cross-encoder reranking (optional, configurable)
  → Select top 5-8 chunks
  → Build context window
  → Construct system + user prompt
  → LLM generation (streaming optional)
  → Extract citations from retrieved chunks
  → Return answer + citations
```

## Integration Patterns

- **All external integrations behind interfaces**: `EmbeddingProvider`, `LLMProvider`, `VectorStore`, `DocumentLoader` — these are abstract base classes. Production code depends on the interface, not the concrete implementation.
- **Dependency injection**: FastAPI `Depends()` wires concrete implementations at request time.
- **No mock implementations in production paths**: test doubles exist only in `tests/`.
- **LangSmith tracing**: opt-in via `LANGSMITH_API_KEY` env var; application runs correctly without it.

## Persistence Strategy

- **PostgreSQL** stores all relational metadata: documents, chunks metadata, conversations, messages, ingestion jobs.
- **Qdrant** stores vector embeddings with chunk payload (document_id, chunk_index, page_number, section_name, content, source).
- **File storage**: uploaded originals saved to a configured `STORAGE_PATH` directory, mounted as a Docker volume.
- **Redis** (optional): used only for rate limiting and optional background job queuing if `REDIS_URL` is configured.

## Incremental Indexing Invariant

The Qdrant collection is **append-only during uploads** and **selective-delete during deletions**. The collection is never dropped, truncated, or recreated during normal operation. This invariant must be enforced at the service layer.

## Async Strategy

- FastAPI route handlers are `async def` by default.
- Database operations use `AsyncSession` via `asyncpg`.
- Embedding and LLM calls are awaited (OpenAI async client).
- CPU-bound document parsing (PDF, DOCX) runs in a thread pool executor (`asyncio.run_in_executor`).

## Configuration

All tunables are in environment variables (`.env` / Docker env), never hardcoded:
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_EMBEDDING_MODEL`
- `QDRANT_URL`, `QDRANT_COLLECTION_NAME`
- `DATABASE_URL`, `REDIS_URL`
- `CHUNK_SIZE`, `CHUNK_OVERLAP`, `RETRIEVAL_TOP_K`, `FINAL_CONTEXT_CHUNKS`
- `MAX_UPLOAD_SIZE_MB`, `STORAGE_PATH`
- `LANGSMITH_API_KEY` (optional)
- `CORS_ORIGINS`
