# Testing Standards

## Principles

- Tests live alongside features; testing is never deferred to a separate phase.
- Mock all external paid APIs (OpenAI, LangSmith) in automated test suites.
- Property-based tests validate universal correctness; unit tests validate specific examples.
- Integration tests verify system wiring against real local infrastructure (Postgres, Qdrant).
- Never ship a mandatory feature without tests.

## Test Categories

### Unit Tests (Pytest)

Cover pure functions and service logic in isolation:

| Area | What to test |
|------|-------------|
| File validation | MIME allowlist, extension allowlist, size limits, path traversal rejection |
| SHA-256 checksum | Determinism, different files produce different hashes |
| Document loaders | Text extraction from PDF/DOCX/TXT/MD/PPTX/CSV/XLSX |
| Text cleaning | Whitespace normalisation, encoding fixes |
| Chunker | Chunk size bounds, overlap, no empty chunks, metadata preservation |
| Embedding service | Correct input → output shape; mock provider |
| Retrieval service | RRF merge correctness, deduplication, threshold filtering |
| Prompt builder | System prompt structure, context injection, answer mode variants |
| Citation extractor | Only retrieved chunk sources appear in citations |
| Duplicate detector | Same hash → duplicate; different hash → not duplicate |
| Error handling | Each custom exception type maps to correct HTTP status |

### Integration Tests (Pytest + HTTPX + real services)

Require local Docker Compose stack running:

| Test | Scope |
|------|-------|
| PostgreSQL integration | CRUD for documents, chunks, conversations, messages, jobs |
| Qdrant integration | Upsert vectors, similarity search, metadata filter, delete by doc_id |
| Full ingestion pipeline | Upload → index → verify chunk count in DB and Qdrant |
| Incremental upload | Upload doc A, then doc B; verify A still indexed |
| Document deletion | Delete doc → verify 0 chunks in Qdrant, status updated in DB |
| Document reprocessing | Mark failed → reprocess → verify indexed |
| Semantic search | Query returns ranked results with correct metadata |
| Hybrid search | Dense + keyword results merged with RRF |
| RAG answer generation | Full pipeline with mock LLM returns structured answer + citations |
| Conversation history | Multi-turn conversation resolves follow-up context |

### End-to-End Tests

Manual or automated sequence (see product requirements for the 11-step E2E test scenario). Automated E2E uses mocked LLM to avoid cost but real Qdrant and Postgres.

### Frontend Tests (Vitest + React Testing Library)

| Area | What to test |
|------|-------------|
| DocumentUploadPanel | Renders, accepts files, shows progress states |
| ChatInterface | Sends message, displays response, renders citations |
| ConversationSidebar | Lists conversations, creates new, selects |
| AnswerModeSelector | Changes mode, reflects in next request |
| ErrorBoundary | Displays fallback on API error |

## Mock Strategy

- **OpenAI LLM**: return fixture JSON responses; never call real API in automated tests.
- **OpenAI Embeddings**: return deterministic fixed-dimension vectors (e.g., all 0.1 values or hashed).
- **LangSmith**: disabled in test environment (`LANGSMITH_API_KEY` unset).
- Use `pytest-mock` / `unittest.mock` for Python mocks.
- Use `msw` (Mock Service Worker) for frontend API mocking in Vitest.

## Test Configuration

- `pytest.ini` or `pyproject.toml` configures test paths, markers, and env.
- Test markers: `unit`, `integration`, `e2e`, `slow`.
- Integration tests run against `docker-compose.test.yml` or the main stack.
- `TESTING=true` environment variable disables rate limiting and sets mock providers.

## Coverage Requirements

- Unit test coverage: ≥ 80% for `app/services/` and `app/core/`.
- Integration tests: cover all API endpoints with at least one happy-path and one error-path test.
- Property tests: one per correctness property defined in design.md.

## Property-Based Test Configuration

- Use `hypothesis` (Python) for backend property tests.
- Use `fast-check` for TypeScript/frontend property tests if applicable.
- Minimum 100 iterations per property test (`settings(max_examples=100)`).
- Each property test tagged with: `# Feature: ai-interview-assistant, Property N: <description>`.

## Separate Live Integration Suite

- `tests/live/` contains tests that call real OpenAI API.
- Marked with `@pytest.mark.live` and excluded from default `pytest` run.
- Run with: `pytest -m live` after setting real `OPENAI_API_KEY`.
- These tests are for manual validation only; never required in CI.
