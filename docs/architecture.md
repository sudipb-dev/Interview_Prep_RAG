# Architecture Overview

## System Components

The AI Interview Knowledge Assistant consists of three main layers:

### 1. Document Ingestion Pipeline

Transforms uploaded files into searchable vector embeddings:

```
FileValidator → ChecksumCalculator → DuplicateDetector
    → StorageService → DocumentRepository.create
    → DocumentLoader → TextCleaner → DocumentChunker
    → EmbeddingService → QdrantVectorStore.upsert
    → DocumentRepository.save_chunks → Status = Indexed
```

**Key responsibilities:**
- `FileValidator` — validates extension, MIME type, file size, and readability; sanitizes filename
- `ChecksumCalculator` — streams file in 64 KB chunks to compute a SHA-256 fingerprint
- `DuplicateDetector` — queries `documents.file_hash` before accepting a new upload
- `DocumentChunker` — uses LangChain `RecursiveCharacterTextSplitter` with ~1000 token chunks and 150 token overlap
- `EmbeddingService` — batches up to 100 texts per OpenAI API call

### 2. RAG Retrieval and Generation Engine

Answers questions using retrieved context:

```
Query → embed_query → dense_search + keyword_search
      → RRF merge (k=60) → deduplicate → threshold filter
      → top 6 chunks → build_context → build_messages (+ history)
      → LLM.generate → extract_citations → save_messages → Response
```

**Key responsibilities:**
- `RetrievalEngine` — hybrid dense + keyword search with Reciprocal Rank Fusion
- `ContextBuilder` — formats chunks into a delimited `<context>` block per LLM call
- `PromptBuilder` — assembles system prompt with per-mode instructions and conversation history
- `AnswerGenerator` — skips LLM call and returns abstention string when no chunks meet the threshold
- `CitationExtractor` — builds citations exclusively from retrieved chunks; never fabricates

### 3. API and Frontend Layer

- **FastAPI** REST API with OpenAPI docs at `/api/docs`
- **React 18** frontend with document manager and chat interface
- **React Query** for server state management and status polling
- **Structured logging** via `structlog` with per-request UUID injection
- **LangSmith** tracing when `LANGSMITH_API_KEY` is configured

---

## Data Model

### PostgreSQL tables

| Table | Purpose |
|---|---|
| `documents` | Document metadata, status, file hash |
| `document_chunks` | Per-chunk text, metadata, page/section info |
| `conversations` | Conversation title and timestamps |
| `messages` | Per-turn role/content/citations |
| `ingestion_jobs` | Pipeline status transitions per document |

### Qdrant collection

Collection name: `interview_knowledge` (configurable)

Each point stores:
- Dense vector (1536-dim, `text-embedding-3-small`)
- Payload: `document_id`, `document_name`, `chunk_id`, `page_number`, `section_name`, `content`

---

## Answer Modes

| Mode | Description |
|---|---|
| `quick` | 1-2 minute interview-ready summary |
| `detailed` | Comprehensive explanation with examples (default) |
| `deep_dive` | Internals, architecture, edge cases |
| `interview` | Structured for speaking aloud in an interview |
| `code` | Implementation-focused with working code examples |

---

## Security and Reliability Notes

- **Path traversal guard** — `StorageService` validates that the resolved storage path starts with `STORAGE_PATH`
- **Failure compensation** — if a post-embedding stage fails, partial Qdrant vectors are deleted and the job is marked `Failed`
- **Abstention** — the LLM is not called when no chunks meet `MIN_RELEVANCE_SCORE`; the system returns a canned "not found" message instead
- **No secrets in logs** — API keys and document content are explicitly excluded from structured log entries
