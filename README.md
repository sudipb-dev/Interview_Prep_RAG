# AI Interview Knowledge Assistant

> A production-grade RAG-powered interview preparation platform — upload your study materials and ask technical questions grounded in your own documents.

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://react.dev)
[![Qdrant](https://img.shields.io/badge/Qdrant-1.9-red)](https://qdrant.tech)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Table of Contents

- [What It Does](#what-it-does)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Supported Document Formats](#supported-document-formats)
- [Uploading Documents](#uploading-documents)
- [Asking Questions](#asking-questions)
- [Adding Documents Incrementally](#adding-documents-incrementally)
- [API Reference](#api-reference)
- [Running Tests](#running-tests)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Known Limitations](#known-limitations)
- [Contributing](#contributing)

---

## What It Does

Upload your interview preparation PDFs, DOCX files, notes, and markdown documents. Ask technical questions in natural language. The system retrieves the most relevant sections from **your** documents and generates a grounded, cited answer — it never makes things up. If the answer isn't in your documents, it says so explicitly.

**Key capabilities:**
- 📄 Upload PDF, DOCX, PPTX, XLSX, TXT, Markdown, CSV
- 🔍 Hybrid semantic + keyword search with Reciprocal Rank Fusion
- 💬 Multi-turn conversations with context memory
- 📌 Source citations with page number and section reference
- 🎯 5 answer modes: Quick, Detailed, Deep Dive, Interview Mode, Code Mode
- ♻️ Incremental knowledge base — add documents any time without data loss
- 🛡️ Abstention when documents don't cover the question (no hallucinations)
- 🐳 Single-command Docker Compose startup

---

## Architecture

```
┌────────────────────────────────────────────────────────┐
│                  React Frontend (port 3000)             │
│   Document Manager UI   │   Chat Interface              │
└──────────────┬──────────┴──────────┬────────────────────┘
               │  REST / SSE         │
┌──────────────▼─────────────────────▼────────────────────┐
│              FastAPI Backend (port 8000)                 │
│  ┌─────────────────┐    ┌────────────────────────────┐  │
│  │ Ingestion        │    │  RAG Orchestrator           │  │
│  │ Pipeline         │    │  Query → Retrieve → Answer │  │
│  │ Validate→Chunk   │    │  → Citation → Persist       │  │
│  │ →Embed→Index     │    └───────────────┬────────────┘  │
│  └────────┬─────────┘                   │               │
└───────────┼─────────────────────────────┼───────────────┘
            │ Vectors                     │ Vectors+SQL
     ┌──────▼──────┐              ┌───────▼──────┐
     │   Qdrant    │              │  PostgreSQL  │
     │  (port 6333)│              │  (port 5432) │
     └─────────────┘              └──────────────┘
              OpenAI API (Embeddings + LLM)
```

### RAG Pipeline

```
Upload → Validate → SHA-256 Dedup → Store → Load → Clean
       → Chunk (1000 tok / 150 overlap) → Embed (OpenAI batch)
       → Upsert Qdrant → Index
```

```
Query → Embed → Dense Search + Keyword Search (parallel)
      → RRF Merge (k=60) → Dedup → Threshold Filter
      → Top 6 Chunks → Build Context → LLM Generate
      → Extract Citations → Persist → Return Response
```

---

## Technology Stack

| Layer | Technology | Version |
|---|---|---|
| Frontend | React + TypeScript + Vite | 18 / 5.4 / 5.3 |
| Styling | Tailwind CSS | 3.4 |
| State management | TanStack React Query | 5.x |
| Backend | FastAPI + Uvicorn | 0.111 / 0.29 |
| ORM | SQLAlchemy (async) + Alembic | 2.0 / 1.13 |
| Validation | Pydantic v2 | 2.7 |
| AI / RAG | LangChain + OpenAI SDK | 0.2 / 1.30 |
| Embeddings | text-embedding-3-small | 1536-dim |
| LLM | gpt-4o-mini (configurable) | — |
| Vector DB | Qdrant | 1.9 |
| Relational DB | PostgreSQL | 16 |
| Cache / Queue | Redis | 7 |
| Containers | Docker Compose | v2 |
| Logging | structlog | 24.2 |

---

## Prerequisites

- **Docker Desktop** (or Docker Engine + Compose v2)
- **OpenAI API key** — [get one here](https://platform.openai.com/api-keys)
- Git

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/sudipb-dev/Interview_Prep_RAG.git
cd Interview_Prep_RAG

# 2. Configure environment
cp .env.example .env
```

Open `.env` and set your OpenAI API key:

```env
OPENAI_API_KEY=sk-your-key-here
```

```bash
# 3. Start everything (first run builds images ~3-5 min)
docker-compose up --build

# 4. Access the application
```

| Service | URL |
|---|---|
| **Frontend** | http://localhost:3000 |
| **API Docs** | http://localhost:8000/api/docs |
| **Qdrant Dashboard** | http://localhost:6333/dashboard |

---

## Configuration

All configuration is via environment variables. Copy `.env.example` to `.env` and edit:

| Variable | Default | Required | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | — | ✅ Yes | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o-mini` | No | LLM for answer generation |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | No | Embedding model — **do not change after first run** |
| `OPENAI_EMBEDDING_DIMENSION` | `1536` | No | Must match the embedding model |
| `QDRANT_COLLECTION_NAME` | `interview_knowledge` | No | Qdrant collection name |
| `MAX_UPLOAD_SIZE_MB` | `50` | No | Per-file upload size limit |
| `CHUNK_SIZE` | `1000` | No | Approximate tokens per chunk |
| `CHUNK_OVERLAP` | `150` | No | Token overlap between chunks |
| `RETRIEVAL_TOP_K` | `10` | No | Candidates retrieved per search type |
| `FINAL_CONTEXT_CHUNKS` | `6` | No | Chunks sent to the LLM |
| `MIN_RELEVANCE_SCORE` | `0.0` | No | Threshold below which chunks are dropped |
| `HISTORY_TURNS` | `4` | No | Conversation turns included in context |
| `LANGSMITH_API_KEY` | — | No | Enables LangSmith tracing (optional) |
| `DEBUG` | `false` | No | Enables debug logs and SQLAlchemy echo |

> Database and Qdrant URLs are automatically set inside Docker Compose and do not need to be changed for local use.

---

## Supported Document Formats

| Format | Extension | Metadata Preserved |
|---|---|---|
| PDF | `.pdf` | Page numbers |
| Word | `.docx` | Heading structure / sections |
| PowerPoint | `.pptx` | Slide numbers / titles |
| Excel | `.xlsx` | Sheet names |
| Plain text | `.txt` | — |
| Markdown | `.md` | — |
| CSV | `.csv` | — |

Maximum file size: **50 MB** per file (configurable via `MAX_UPLOAD_SIZE_MB`)

---

## Uploading Documents

### Via the UI

1. Open http://localhost:3000
2. Click **Documents** in the top navigation
3. Drag & drop your files or click to browse
4. Watch the status badge: `Uploaded → Processing → Embedding → Indexed`
5. Once `Indexed`, switch to **Chat** and start asking questions

### Via the API

```bash
# Single file
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@/path/to/Java_Notes.pdf"

# Bulk upload
curl -X POST http://localhost:8000/api/v1/documents/bulk \
  -F "files=@SpringSecurity.pdf" \
  -F "files=@Microservices.pdf"

# Check processing status
curl http://localhost:8000/api/v1/documents/{id}/status
```

### Using the Included Sample Data

```bash
# After docker-compose up — uploads 3 demo documents
bash scripts/ingest_samples.sh
```

This ingests three synthetic demo documents:
- `java-hashmap-internals.md` — HashMap, load factor, collision handling
- `spring-boot-architecture.md` — Auto-configuration, IoC, embedded server
- `kafka-fundamentals.md` — Partitions, consumer groups, delivery semantics

---

## Asking Questions

### Via the UI

1. Go to http://localhost:3000/chat
2. Click **+ New Conversation**
3. Choose an answer mode from the dropdown
4. Type your question and press **Enter**

### Via the API

```bash
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How does HashMap handle collisions in Java?",
    "answer_mode": "detailed"
  }'
```

**Answer Modes:**

| Mode | Description |
|---|---|
| `quick` | Concise 1-2 minute interview-ready answer |
| `detailed` | Comprehensive explanation with examples (default) |
| `deep_dive` | Internals, architecture, edge cases |
| `interview` | Structured for speaking aloud in an interview |
| `code` | Implementation-focused with working code examples |

**Follow-up questions work too** — the system remembers conversation context:
```
Q: Explain HashMap
Q: How does collision handling work?    ← understands this references HashMap
Q: What happens when the threshold is reached?
```

---

## Adding Documents Incrementally

Upload new documents at any time — the existing knowledge base is never touched:

```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@/path/to/SystemDesign.pdf"
```

Data persists across Docker restarts via named volumes (`postgres_data`, `qdrant_data`, `document_storage`).

---

## API Reference

Full interactive docs: http://localhost:8000/api/docs

### Documents

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/documents/upload` | Upload a document |
| `POST` | `/api/v1/documents/bulk` | Upload multiple documents |
| `GET` | `/api/v1/documents` | List all documents (paginated) |
| `GET` | `/api/v1/documents/{id}` | Get document detail |
| `GET` | `/api/v1/documents/{id}/status` | Poll processing status |
| `GET` | `/api/v1/documents/{id}/chunks` | List document chunks |
| `POST` | `/api/v1/documents/{id}/reprocess` | Reprocess a failed document |
| `DELETE` | `/api/v1/documents/{id}` | Delete document + vectors |

### Chat & Conversations

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/chat/ask` | Ask a question (sync) |
| `POST` | `/api/v1/chat/stream` | Ask a question (SSE stream) |
| `GET` | `/api/v1/conversations` | List conversations |
| `POST` | `/api/v1/conversations` | Create a conversation |
| `GET` | `/api/v1/conversations/{id}` | Get conversation + messages |
| `DELETE` | `/api/v1/conversations/{id}` | Delete conversation |

### Search & Admin

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/search/semantic` | Direct semantic search |
| `POST` | `/api/v1/search/hybrid` | Direct hybrid search |
| `GET` | `/api/v1/admin/knowledge-base/stats` | Knowledge base statistics |
| `GET` | `/api/v1/admin/ingestion/jobs` | Ingestion job history |
| `GET` | `/api/v1/health` | Liveness check |
| `GET` | `/api/v1/health/ready` | Readiness check (Postgres + Qdrant) |

---

## Running Tests

```bash
# Backend unit tests — no external services required (69 tests)
docker-compose exec backend pytest tests/unit/ -v

# Or locally with py launcher (Windows):
cd backend
py -m pytest tests/unit/ -v

# Integration tests — requires running Docker stack
docker-compose exec backend pytest tests/integration/ -v

# Frontend tests
docker-compose exec frontend npm test
```

---

## Project Structure

```
Interview_Prep_RAG/
├── backend/
│   ├── app/
│   │   ├── api/v1/            # health, documents, chat, conversations, search, admin
│   │   ├── core/              # config, database, exceptions, logging, tracing
│   │   ├── integrations/      # openai_embedding, openai_llm, qdrant_client, mocks
│   │   ├── models/            # SQLAlchemy ORM: Document, Conversation, Message, ...
│   │   ├── repositories/      # DocumentRepository, ConversationRepository, ...
│   │   ├── schemas/           # Pydantic v2 request/response schemas
│   │   └── services/
│   │       ├── document/      # FileValidator, StorageService, Loaders, TextCleaner
│   │       ├── ingestion/     # DocumentChunker, IngestionPipeline, ReprocessingService
│   │       ├── retrieval/     # RetrievalEngine, RRFMerger, Deduplicator
│   │       ├── rag/           # RAGOrchestrator, AnswerGenerator, CitationExtractor
│   │       └── conversation/  # ConversationService
│   ├── migrations/            # Alembic: 001_initial_schema.py
│   ├── tests/unit/            # 69 unit tests (all passing)
│   ├── requirements.txt
│   ├── alembic.ini
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/        # DocumentUploadPanel, DocumentList, ChatMessageList, ...
│   │   ├── pages/             # ChatPage, DocumentsPage
│   │   ├── services/          # api.ts, queryKeys.ts
│   │   └── types/             # TypeScript type definitions
│   ├── package.json
│   └── Dockerfile
├── sample-data/               # Synthetic demo documents (HashMap, Spring Boot, Kafka)
├── docs/                      # architecture.md, api-guide.md, rag-pipeline.md, troubleshooting.md
├── scripts/                   # ingest_samples.sh, health_check.sh, reset_db.sh
├── docker-compose.yml
├── .env.example               # Copy to .env and add your OPENAI_API_KEY
├── .gitignore
└── README.md
```

---

## Troubleshooting

### Documents stuck in Processing / Failed

```bash
docker-compose logs backend --tail=50
# Then reprocess via UI or:
curl -X POST http://localhost:8000/api/v1/documents/{id}/reprocess
```

### Empty answers / always abstaining

```bash
# Verify documents are indexed
curl http://localhost:8000/api/v1/admin/knowledge-base/stats
# → indexed_documents and qdrant_points should be > 0
```

### Qdrant unreachable

```bash
docker-compose restart qdrant
curl http://localhost:6333/healthz
```

### Database migration error

```bash
docker-compose exec backend alembic upgrade head
```

### Port conflicts

Edit the host-side port mappings in `docker-compose.yml` (left side of `:`).

### Reset everything (destructive)

```bash
bash scripts/reset_db.sh
```

Full troubleshooting guide: [`docs/troubleshooting.md`](docs/troubleshooting.md)

---

## Stopping and Restarting

```bash
# Stop — data is preserved in volumes
docker-compose down

# Restart without rebuild
docker-compose up

# Full reset — deletes all data
bash scripts/reset_db.sh
```

---

## Known Limitations

1. **Single-user** — no authentication. All documents and conversations are shared.
2. **Synchronous ingestion** — large documents may take 30-60s. Architecture is ready for a Celery/ARQ worker.
3. **OpenAI required** — embeddings and LLM both need a paid API key. Tests use mocks and work offline.
4. **Keyword search approximation** — Qdrant `MatchText` is used (not true BM25). Works well for exact terms.
5. **No document versioning UI** — reprocess replaces all chunks for a document.

---

## Contributing

Pull requests are welcome. For large changes please open an issue first.

1. Fork the repository
2. Create your feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "Add my feature"`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## License

MIT © [sudipb-dev](https://github.com/sudipb-dev)

---

*Built with [Kiro](https://kiro.dev) — AI-powered development environment*
