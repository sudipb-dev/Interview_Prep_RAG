# Implementation Plan: AI Interview Knowledge Assistant

## Overview

This plan breaks the implementation into discrete, incrementally testable tasks organized by domain. Each task references the specific requirements it satisfies. Tests are co-located with the features they validate. The dependency graph at the end defines which tasks can run in parallel.

---

## Tasks

- [x] 1. Project scaffolding and configuration
  - [x] 1.1 Initialize backend Python project structure
    - Create directory tree: `backend/app/{api,core,models,schemas,repositories,services/{document,ingestion,embedding,retrieval,rag,conversation},integrations,workers,utils}`
    - Create `backend/requirements.txt` with pinned versions for: fastapi, uvicorn[standard], pydantic[v2], sqlalchemy[asyncio], asyncpg, alembic, openai, qdrant-client, langchain, langchain-openai, langchain-community, pymupdf, pypdf, python-docx, python-pptx, openpyxl, python-magic, hypothesis, pytest, pytest-asyncio, httpx, structlog
    - Create `backend/app/core/config.py` with `Settings` class (Pydantic BaseSettings) loading all env vars: OPENAI_API_KEY, OPENAI_MODEL, OPENAI_EMBEDDING_MODEL, DATABASE_URL, QDRANT_URL, QDRANT_COLLECTION_NAME, STORAGE_PATH, MAX_UPLOAD_SIZE_MB, CHUNK_SIZE, CHUNK_OVERLAP, RETRIEVAL_TOP_K, FINAL_CONTEXT_CHUNKS, MIN_RELEVANCE_SCORE, RERANKING_ENABLED, HISTORY_TURNS, CORS_ORIGINS, LANGSMITH_API_KEY (optional)
    - Create `backend/app/main.py` with FastAPI app, CORS middleware, router registration, startup/shutdown lifecycle
    - _Requirements: 16.1, 16.2, 17.1_

  - [x] 1.2 Initialize frontend React/TypeScript project
    - Scaffold with `npm create vite@latest frontend -- --template react-ts`
    - Install: tailwindcss, @tanstack/react-query, react-router-dom, axios, react-markdown, react-syntax-highlighter, @types/react-syntax-highlighter
    - Configure Tailwind CSS, React Query `QueryClientProvider`, React Router
    - Create directory structure: `src/{components,pages,hooks,services,types,layouts}`
    - _Requirements: 10.1, 10.2_

  - [x] 1.3 Set up PostgreSQL schema and Alembic migrations
    - Configure `backend/migrations/` with Alembic
    - Create initial migration creating all 5 tables: `documents`, `document_chunks`, `conversations`, `messages`, `ingestion_jobs` with all columns, constraints, and indexes defined in design.md
    - Create `backend/app/core/database.py` with async SQLAlchemy engine and session factory
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5, 14.6, 14.7, 14.8_

  - [x] 1.4 Create Docker Compose and infrastructure files
    - Create `docker-compose.yml` with services: `frontend` (port 3000), `backend` (port 8000), `postgres` (internal only), `qdrant` (internal only), optionally `redis`
    - Add health checks for postgres (pg_isready), qdrant (HTTP /healthz), and backend (/api/v1/health)
    - Add `depends_on` with condition `service_healthy` for backend → postgres, backend → qdrant
    - Add named volumes: `postgres_data`, `qdrant_data`, `document_storage`
    - Create `backend/Dockerfile` (multi-stage: builder + runtime, non-root user)
    - Create `frontend/Dockerfile` (multi-stage: build + nginx)
    - Create `.env.example` documenting all environment variables
    - Create `.gitignore` and `.dockerignore` files
    - _Requirements: 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.7_

- [x] 2. Abstract interfaces and base classes
  - [x] 2.1 Define integration interfaces
    - Create `backend/app/integrations/base.py` with abstract base classes: `BaseEmbeddingProvider`, `BaseLLMProvider`, `BaseVectorStore`, `BaseDocumentLoader`
    - Create `backend/app/core/exceptions.py` with exception hierarchy: `AssistantError`, `ValidationError`, `DuplicateDocumentError`, `DocumentNotFoundError`, `ConversationNotFoundError`, `IngestionError`, `RetrievalError`, `LLMError`
    - Create `backend/app/core/error_handlers.py` with FastAPI exception handlers mapping each exception to HTTP status and `ErrorResponse` schema
    - _Requirements: 12.7, 16.5_

  - [x] 2.2 Define core Pydantic schemas
    - Create `backend/app/schemas/` with: `DocumentSchemas` (upload response, document summary, document detail, chunk summary), `ChatSchemas` (chat request, chat response, citation), `ConversationSchemas` (conversation summary, message, conversation detail), `SearchSchemas` (search request, search result), `AdminSchemas` (knowledge base stats, ingestion job detail), `ErrorSchema`
    - _Requirements: 12.6, 12.7_

- [x] 3. Database models and repositories
  - [x] 3.1 Create SQLAlchemy ORM models
    - Create `backend/app/models/document.py` with `Document` and `DocumentChunk` mapped classes (Mapped[] annotations, SQLAlchemy 2.x style)
    - Create `backend/app/models/conversation.py` with `Conversation` and `Message` mapped classes
    - Create `backend/app/models/ingestion_job.py` with `IngestionJob` mapped class
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5_

  - [x] 3.2 Implement document repository
    - Create `backend/app/repositories/document_repository.py` implementing: `create_document`, `find_by_hash`, `find_by_id`, `update_status`, `list_documents` (paginated, filterable), `delete_document`, `save_chunks`, `list_chunks`
    - All methods async with `AsyncSession`
    - _Requirements: 5.1, 5.2, 5.3, 2.3, 14.8_

  - [x] 3.3 Implement conversation and message repository
    - Create `backend/app/repositories/conversation_repository.py` implementing: `create_conversation`, `get_conversation`, `list_conversations`, `delete_conversation`, `save_message`, `get_messages`, `get_last_n_turns`
    - _Requirements: 9.1, 9.2, 9.5, 9.6_

  - [x] 3.4 Implement ingestion job repository
    - Create `backend/app/repositories/ingestion_job_repository.py` implementing: `create_job`, `update_status`, `get_job_by_document`, `list_jobs` (filterable by status)
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [ ]* 3.5 Write unit tests for repositories
    - Test all CRUD operations against a test PostgreSQL database
    - Test unique constraint enforcement on `documents.file_hash`
    - Test cascade delete (document → chunks, conversation → messages)
    - _Requirements: 18.1, 18.2_

- [x] 4. File validation and storage
  - [x] 4.1 Implement FileValidator
    - Create `backend/app/services/document/file_validator.py`
    - Validate extension against `ALLOWED_EXTENSIONS = {pdf, docx, txt, md, pptx, csv, xlsx}`
    - Validate MIME type using `python-magic` against `ALLOWED_MIME_TYPES`
    - Validate file size ≤ `MAX_UPLOAD_SIZE_MB`
    - Validate file is readable (seek to 0, read first byte)
    - Sanitize filename: strip path components, replace unsafe characters, truncate
    - Raise `ValidationError` with descriptive message on each failure
    - _Requirements: 1.1, 1.2, 1.3, 1.5, 1.6_

  - [x] 4.2 Implement StorageService
    - Create `backend/app/services/document/storage_service.py`
    - Store file to `STORAGE_PATH / document_id / sanitised_filename`
    - Validate resolved path starts with `STORAGE_PATH` (path traversal guard)
    - Return absolute storage path on success
    - _Requirements: 1.6, 16.5_

  - [x] 4.3 Implement ChecksumCalculator
    - Create `backend/app/services/document/checksum_calculator.py`
    - Stream file content in 64KB chunks to compute SHA-256 (memory-safe for large files)
    - Return hex-encoded hash string
    - _Requirements: 2.1_

  - [ ]* 4.4 Write property test for file validation — Property 1
    - **Property 1: File Type Validation Completeness**
    - **Validates: Requirements 1.1, 1.2**
    - Use Hypothesis to generate random (extension, mime_type) pairs; verify accept/reject matches allowlist logic exactly
    - _Feature: ai-interview-assistant, Property 1_

  - [ ]* 4.5 Write property test for SHA-256 determinism — Property 2
    - **Property 2: SHA-256 Hash Determinism**
    - **Validates: Requirements 2.1**
    - Use Hypothesis `st.binary()` to generate random file content; verify hash(x) == hash(x) and hash(x) != hash(y) for x ≠ y
    - _Feature: ai-interview-assistant, Property 2_

- [x] 5. Document loaders and text extraction
  - [x] 5.1 Implement format-specific document loaders
    - Create `backend/app/services/document/loaders/` package with:
      - `pdf_loader.py` (PyMuPDF, preserves page numbers)
      - `docx_loader.py` (python-docx, preserves headings)
      - `pptx_loader.py` (python-pptx, preserves slide numbers)
      - `xlsx_loader.py` (openpyxl, sheet/row metadata)
      - `text_loader.py` (TXT, MD, CSV native)
    - Each loader implements `BaseDocumentLoader`
    - Each loader returns `List[DocumentPage(page_number, content, section_name)]`
    - Create `backend/app/services/document/loader_registry.py` that maps extension → loader
    - _Requirements: 2.4, 2.5_

  - [x] 5.2 Implement TextCleaner
    - Create `backend/app/services/document/text_cleaner.py`
    - Normalise whitespace (collapse multiple spaces/newlines to single)
    - Fix common encoding issues (replace replacement characters)
    - Strip headers/footers boilerplate patterns (configurable regex)
    - Preserve structural markers (heading markers, section breaks)
    - _Requirements: 2.4_

  - [ ]* 5.3 Write unit tests for document loaders
    - Test each loader against a small synthetic test document in each format
    - Verify page numbers are preserved in PDF/PPTX output
    - Verify heading structure preserved in DOCX output
    - Verify non-empty content returned for all formats
    - _Requirements: 18.1_

- [x] 6. Document chunking
  - [x] 6.1 Implement DocumentChunker
    - Create `backend/app/services/ingestion/document_chunker.py`
    - Use LangChain `RecursiveCharacterTextSplitter` with token-based splitting
    - Configure chunk_size ≈ 1000 tokens, chunk_overlap ≈ 150 tokens
    - Respect paragraph and heading boundaries (split on `\n\n`, `\n`, ` ` in order)
    - Assign metadata to each chunk: `document_id`, `document_name`, `document_type`, `chunk_id` (UUID), `chunk_index`, `page_number`, `section_name`, `content_hash` (SHA-256 of content), `source`, `created_at`
    - Filter out empty/whitespace-only chunks
    - _Requirements: 2.6, 2.7_

  - [ ]* 6.2 Write property test for chunk validity invariant — Property 4
    - **Property 4: Chunk Validity Invariant**
    - **Validates: Requirements 2.6, 2.7**
    - Use Hypothesis `st.text(min_size=100)` to generate random document text
    - For each generated text: assert all chunks non-empty, all required metadata fields present, chunk_index sequential
    - _Feature: ai-interview-assistant, Property 4_

- [x] 7. Embedding service
  - [x] 7.1 Implement OpenAI embedding provider
    - Create `backend/app/integrations/openai_embedding.py` implementing `BaseEmbeddingProvider`
    - Use `openai.AsyncOpenAI` client with `text-embedding-3-small` (configurable)
    - Implement batching: send up to 100 texts per API call
    - Expose `dimension` property returning the model's output dimension (1536 for text-embedding-3-small)
    - Raise `IngestionError` on API failure with retry context
    - _Requirements: 2.8, 13.2_

  - [x] 7.2 Implement mock embedding provider for tests
    - Create `backend/app/integrations/mock_embedding.py` implementing `BaseEmbeddingProvider`
    - Returns deterministic fixed-dimension vectors (hash-seeded random float list)
    - Used in all automated tests to avoid OpenAI API calls
    - _Requirements: 18.4_

  - [ ]* 7.3 Write unit tests for embedding service
    - Test batch size boundary (exactly 100, over 100, under 100)
    - Test that mock provider returns vectors of correct dimension
    - Test error handling when API returns error
    - _Requirements: 18.1_

- [x] 8. Vector store integration
  - [x] 8.1 Implement Qdrant vector store client
    - Create `backend/app/integrations/qdrant_client.py` implementing `BaseVectorStore`
    - Implement `ensure_collection_exists()`: create collection with HNSW config if not exists, validate vector dimension matches embedding model
    - Implement `upsert(points)`: batch upsert with document_id-scoped point IDs
    - Implement `search(vector, top_k, filters)`: cosine similarity search with optional payload filter
    - Implement `keyword_search(query_text, top_k, filters)`: sparse/keyword search
    - Implement `delete_by_document_id(document_id)`: delete all points with matching payload filter
    - Implement `health_check()`: verify collection exists and is accessible
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7_

  - [ ]* 8.2 Write property test for chunk content round-trip — Property 8
    - **Property 8: Chunk Content Round-Trip**
    - **Validates: Requirements 2.8, 13.4**
    - Use Hypothesis to generate random chunk content strings; upsert to Qdrant test collection, retrieve by chunk_id, assert content field matches exactly
    - _Feature: ai-interview-assistant, Property 8_

  - [ ]* 8.3 Write property test for incremental indexing non-destruction — Property 5
    - **Property 5: Incremental Indexing Non-Destruction**
    - **Validates: Requirements 3.1, 3.2**
    - Generate N chunks for doc A, upsert, generate M chunks for doc B, upsert, verify all N chunks from doc A still retrievable by document_id filter
    - _Feature: ai-interview-assistant, Property 5_

  - [ ]* 8.4 Write property test for duplicate detection idempotence — Property 3
    - **Property 3: Duplicate Detection Idempotence**
    - **Validates: Requirements 2.2, 3.5**
    - Upsert the same set of chunks twice; verify total point count equals first-upload count (not doubled)
    - _Feature: ai-interview-assistant, Property 3_

- [x] 9. Document ingestion pipeline
  - [x] 9.1 Implement IngestionPipeline orchestrator
    - Create `backend/app/services/ingestion/ingestion_pipeline.py`
    - Wire together: FileValidator → ChecksumCalculator → DuplicateDetector → StorageService → DocumentRepository.create → DocumentLoader → TextCleaner → DocumentChunker → EmbeddingService → VectorStoreClient.upsert → DocumentRepository.save_chunks → update status
    - Implement compensation on failure: if post-embedding stage fails, delete partial Qdrant vectors, mark job Failed
    - Update IngestionJob status at each stage transition
    - Return `ProcessingSummary(document_id, total_chunks, status)`
    - _Requirements: 2.1–2.12, 4.1–4.8_

  - [x] 9.2 Implement document reprocessing
    - Create `backend/app/services/ingestion/reprocessing_service.py`
    - Check document is in `Failed` status before allowing reprocess
    - Delete existing partial Qdrant vectors for document_id before reprocessing
    - Create new IngestionJob record, increment attempts counter
    - Re-run full pipeline from extraction stage (file already stored)
    - _Requirements: 4.7, 4.8, 5.3_

  - [ ]* 9.3 Write integration tests for complete ingestion pipeline
    - Test successful ingestion for each supported format using synthetic test documents
    - Verify document status transitions: Uploaded → Processing → Embedding → Indexed
    - Verify chunk count in DB matches Qdrant point count
    - Test duplicate detection: re-upload same file returns existing document_id
    - Test failure compensation: mock embedding failure, verify status=Failed, no partial Qdrant vectors
    - _Requirements: 18.2_

  - [ ]* 9.4 Write integration test for incremental upload preservation
    - Upload doc A, verify indexed; upload doc B, verify doc A still indexed and queryable
    - Restart would be simulated by re-connecting clients
    - _Requirements: 18.2, 3.1–3.3_

- [x] 10. Checkpoint — ingestion pipeline
  - Ensure all ingestion tests pass. Verify the Docker stack starts, a file can be uploaded, and the status reaches `Indexed`. Ask the user if questions arise.

- [x] 11. Retrieval engine
  - [x] 11.1 Implement hybrid retrieval engine
    - Create `backend/app/services/retrieval/retrieval_engine.py`
    - `retrieve(query_vector, query_text, filters, top_k)` method
    - Execute dense search via `VectorStoreClient.search`
    - Execute keyword search via `VectorStoreClient.keyword_search`
    - Apply `RRFMerger.merge(dense_results, keyword_results, k=60)`
    - Apply `Deduplicator.deduplicate(merged)` by chunk_id
    - Apply `ThresholdFilter.filter(results, MIN_RELEVANCE_SCORE)`
    - If `RERANKING_ENABLED`: apply cross-encoder reranker
    - Return top `FINAL_CONTEXT_CHUNKS` (5-8) results
    - _Requirements: 6.1–6.8_

  - [x] 11.2 Implement RRF merger and deduplicator
    - Create `backend/app/services/retrieval/rrf_merger.py`
    - `merge(list_a, list_b, k=60)`: compute RRF scores, merge, sort descending
    - Create `backend/app/services/retrieval/deduplicator.py`
    - `deduplicate(results)`: remove duplicate chunk_ids, keep highest-scored occurrence
    - _Requirements: 6.3, 6.4_

  - [ ]* 11.3 Write property test for RRF merge correctness — Property 6
    - **Property 6: RRF Merge Correctness**
    - **Validates: Requirements 6.3, 6.4**
    - Use Hypothesis to generate two arbitrary ranked lists; verify merged scores follow 1/(rank+60) formula, merged list sorted descending, every input item appears exactly once
    - _Feature: ai-interview-assistant, Property 6_

  - [ ]* 11.4 Write unit tests for retrieval engine
    - Test threshold filtering removes low-score results
    - Test deduplication removes duplicate chunk_ids
    - Test metadata filter passes through to Qdrant call
    - Test that result count is capped at FINAL_CONTEXT_CHUNKS
    - _Requirements: 18.1_

- [x] 12. LLM integration and answer generation
  - [x] 12.1 Implement OpenAI LLM provider
    - Create `backend/app/integrations/openai_llm.py` implementing `BaseLLMProvider`
    - Implement `generate(messages, **kwargs)`: synchronous LLM completion
    - Implement `stream(messages, **kwargs)`: async generator yielding tokens
    - Configure model via `OPENAI_MODEL` env var
    - Log token usage (prompt_tokens, completion_tokens) and estimated cost
    - Raise `LLMError` on API failure
    - _Requirements: 7.1, 15.1_

  - [x] 12.2 Implement mock LLM provider for tests
    - Create `backend/app/integrations/mock_llm.py` implementing `BaseLLMProvider`
    - Returns fixture answer strings based on input prompt hash
    - Used in all automated tests
    - _Requirements: 18.4_

  - [x] 12.3 Implement ContextBuilder and PromptBuilder
    - Create `backend/app/services/rag/context_builder.py`
    - `build_context(chunks)`: format retrieved chunks into delimited `<context>` block with document name, page, section, content per chunk
    - Create `backend/app/services/rag/prompt_builder.py`
    - `build_system_prompt(context, answer_mode)`: assemble system prompt with rules, context, answer-mode instruction
    - `build_messages(system_prompt, history, query)`: assemble OpenAI message list (system + history + current user query)
    - _Requirements: 7.1, 7.7, 9.3, 9.4_

  - [x] 12.4 Implement AnswerGenerator and CitationExtractor
    - Create `backend/app/services/rag/answer_generator.py`
    - `generate(messages, retrieved_chunks)`: call LLM, extract answer text
    - Handle abstention: if 0 chunks provided, return abstention response without LLM call
    - Create `backend/app/services/rag/citation_extractor.py`
    - `extract(retrieved_chunks)`: build `List[Citation]` from retrieved chunks only (no fabrication)
    - Validate: every citation document_name must be from retrieved_chunks
    - _Requirements: 7.2, 7.3, 7.4, 7.5, 7.6, 7.8, 8.1, 8.2, 8.3_

  - [ ]* 12.5 Write property test for citation subset invariant — Property 7
    - **Property 7: Citation Subset Invariant**
    - **Validates: Requirements 7.5, 8.1, 8.2**
    - Use Hypothesis to generate random sets of retrieved chunks; run CitationExtractor; assert all citation document_names are subset of input chunk document_names
    - _Feature: ai-interview-assistant, Property 7_

  - [ ]* 12.6 Write unit tests for prompt and answer generation
    - Test system prompt contains `<context>` delimiter
    - Test abstention response returned when zero chunks provided
    - Test each answer_mode produces different system prompt variant
    - Test conversation history is included in messages (last N turns)
    - _Requirements: 18.1_

- [x] 13. RAG orchestrator
  - [x] 13.1 Implement RAGOrchestrator
    - Create `backend/app/services/rag/rag_orchestrator.py`
    - Wire full pipeline: `get_history` → `embed_query` → `retrieve` → `build_context` → `build_messages` → `generate` → `extract_citations` → `save_messages`
    - Log retrieval latency, LLM latency, chunks retrieved, token counts
    - Configure LangSmith tracing if `LANGSMITH_API_KEY` set
    - _Requirements: 7.1–7.8, 9.3, 9.4, 15.1, 15.4, 15.5_

  - [ ]* 13.2 Write integration test for RAG pipeline with mock LLM
    - Index synthetic test document, ask a question, verify response contains citations from that document
    - Test abstention: ask question with no relevant content, verify abstained=true, citations=[]
    - Test answer mode selection changes prompt variant
    - _Requirements: 18.2_

  - [ ]* 13.3 Write property test for conversation isolation — Property 9
    - **Property 9: Conversation Isolation**
    - **Validates: Requirements 9.9**
    - Create two conversations with distinct messages; for each question in conv A, verify no conv B messages appear in the retrieved history; and vice versa
    - _Feature: ai-interview-assistant, Property 9_

- [x] 14. REST API layer
  - [x] 14.1 Implement document API endpoints
    - Create `backend/app/api/v1/documents.py` with all 8 document endpoints
    - Thin controllers: validate with Pydantic, delegate to `DocumentService`/`IngestionPipeline`
    - Return correct HTTP status codes (202, 200, 404, 409, 422)
    - Add `request_id` to all responses via middleware
    - _Requirements: 1.7, 5.1–5.7, 12.1, 12.2, 12.6, 12.7, 12.8_

  - [x] 14.2 Implement chat and conversation API endpoints
    - Create `backend/app/api/v1/chat.py` with `/chat/ask`, `/chat/stream`
    - Create `backend/app/api/v1/conversations.py` with 4 conversation endpoints
    - Wire `/chat/ask` to `RAGOrchestrator`
    - Wire `/chat/stream` to `RAGOrchestrator` using FastAPI `StreamingResponse` + SSE
    - _Requirements: 9.1–9.7, 12.2, 12.3_

  - [x] 14.3 Implement search and admin API endpoints
    - Create `backend/app/api/v1/search.py` with `/search/semantic` and `/search/hybrid`
    - Create `backend/app/api/v1/admin.py` with `/admin/knowledge-base/stats` and `/admin/ingestion/jobs`
    - Implement `/api/v1/health` and `/api/v1/health/ready` with Postgres + Qdrant checks
    - _Requirements: 12.1, 12.4, 12.5_

  - [ ]* 14.4 Write API integration tests
    - Test all 8 document endpoints (happy path + error paths)
    - Test chat/ask with mock RAG (verify response schema)
    - Test conversation CRUD
    - Test health endpoints return correct status
    - _Requirements: 18.2_

- [x] 15. Checkpoint — backend API complete
  - Ensure all backend tests pass. Verify `GET /api/v1/health/ready` returns 200 with running Docker stack. Ask the user if questions arise.

- [x] 16. Frontend — Document Manager
  - [x] 16.1 Implement document upload components
    - Create `src/components/DocumentUploadPanel.tsx` with drag-and-drop zone (react-dropzone) and click-to-browse
    - Implement multi-file selection and per-file upload progress display
    - Show file name, size, and upload percentage per file
    - Display validation errors for rejected files
    - Call `POST /api/v1/documents/upload` via React Query mutation
    - _Requirements: 11.1, 11.2_

  - [x] 16.2 Implement document list and status display
    - Create `src/components/DocumentList.tsx` displaying all documents with status badges
    - Show filename, file type icon, size, processing status (color-coded), chunk count, error message
    - Implement polling for in-progress documents (every 3s until terminal status)
    - Add filter by file type and sort by upload date
    - Add search input filtering by filename
    - _Requirements: 11.3, 11.4, 11.5, 11.6, 11.8_

  - [x] 16.3 Implement document actions
    - Add delete button with confirmation dialog to each document row
    - Add reprocess button for documents in `failed` status
    - Implement `DELETE /api/v1/documents/{id}` via React Query mutation with optimistic update
    - Implement `POST /api/v1/documents/{id}/reprocess` mutation
    - _Requirements: 11.4, 11.7_

  - [ ]* 16.4 Write frontend tests for Document Manager
    - Test DocumentUploadPanel renders and accepts files
    - Test DocumentList displays status badges correctly
    - Test delete confirmation dialog appears and executes deletion
    - _Requirements: 18.6_

- [x] 17. Frontend — Chat Interface
  - [x] 17.1 Implement conversation sidebar
    - Create `src/components/ConversationSidebar.tsx`
    - List conversations with title and last-updated timestamp
    - "New Conversation" button calling `POST /api/v1/conversations`
    - Click to switch active conversation
    - Delete conversation with inline confirmation
    - Show knowledge base document count indicator
    - _Requirements: 10.7, 10.8, 9.8_

  - [x] 17.2 Implement chat message area
    - Create `src/components/ChatMessageList.tsx`
    - Render user messages (right-aligned) and assistant messages (left-aligned, with citations)
    - Render assistant message content as Markdown (`react-markdown`)
    - Render code blocks with syntax highlighting (`react-syntax-highlighter`, Prism)
    - Show loading skeleton when request in progress
    - _Requirements: 10.1, 10.2, 10.4_

  - [x] 17.3 Implement chat input and controls
    - Create `src/components/ChatInput.tsx`
    - Text input with send button (and Enter key support)
    - Disable send button while request in progress
    - `AnswerModeSelector` dropdown (Quick Answer, Detailed Explanation, Deep Dive, Interview Mode, Code Mode)
    - Copy answer button for each assistant message
    - _Requirements: 10.3, 10.4, 10.6_

  - [x] 17.4 Implement citation display component
    - Create `src/components/CitationList.tsx`
    - Render collapsible citation items showing document name, page number, section name
    - Expand to show full excerpt text and relevance score
    - Display "No sources found" for abstained answers
    - _Requirements: 10.8, 8.4_

  - [x] 17.5 Implement error handling and API service layer
    - Create `src/services/api.ts` with typed functions for all API calls
    - Create `src/services/queryKeys.ts` with typed React Query key constants
    - Implement error boundary component displaying human-readable error messages
    - Implement retry option in error UI
    - _Requirements: 10.5_

  - [ ]* 17.6 Write frontend tests for Chat Interface
    - Test ChatInterface sends message and displays response
    - Test CitationList renders and expands correctly
    - Test AnswerModeSelector updates request payload
    - Test error boundary renders fallback on API failure
    - _Requirements: 18.6_

- [x] 18. Conversation management service
  - [x] 18.1 Implement ConversationService
    - Create `backend/app/services/conversation/conversation_service.py`
    - `create_conversation(title?)`, `get_conversation(id)`, `list_conversations()`, `delete_conversation(id)`, `save_message(conv_id, role, content, citations?)`, `get_last_n_turns(conv_id, n)`
    - Ensure conversation retrieval validates ownership / conversation_id match (isolation)
    - _Requirements: 9.1–9.9_

  - [ ]* 18.2 Write integration tests for conversation service
    - Test multi-turn conversation: ask 3 questions, verify last 4 turns returned correctly
    - Test conversation isolation: two conversations, verify message history not cross-contaminated
    - Test delete conversation removes all messages
    - _Requirements: 18.2_

- [x] 19. Observability and logging
  - [x] 19.1 Implement structured logging
    - Configure `structlog` in `backend/app/core/logging.py` for JSON output in production
    - Add request ID middleware that generates UUID per request and injects into log context
    - Log at appropriate points in pipeline: ingestion start/end, chunk count, embedding duration, retrieval latency, LLM latency, token usage, errors
    - Ensure no API keys or document content appear in log entries
    - _Requirements: 15.1, 15.2, 15.3_

  - [x] 19.2 Configure LangSmith tracing
    - Wrap LangChain chains with LangSmith callbacks when `LANGSMITH_API_KEY` is set
    - Guard with `if settings.LANGSMITH_API_KEY:` — no tracing without key
    - Verify app starts normally with `LANGSMITH_API_KEY` unset
    - _Requirements: 15.4, 15.5_

- [x] 20. Sample data and documentation
  - [x] 20.1 Create synthetic sample documents
    - Create `sample-data/java-hashmap-internals.md` (500+ words, covers HashMap, load factor, collision handling, rehashing)
    - Create `sample-data/spring-boot-architecture.md` (500+ words, covers auto-configuration, IoC, component scan, embedded server)
    - Create `sample-data/kafka-fundamentals.md` (500+ words, covers partitions, consumer groups, offsets, delivery semantics)
    - Each file clearly marked as "DEMO DOCUMENT - NOT FOR PRODUCTION USE"
    - _Requirements: 19.1, 19.2, 19.3_

  - [x] 20.2 Create project documentation
    - Create `docs/architecture.md` with architecture overview and component descriptions
    - Create `docs/api-guide.md` with request/response examples for all endpoints
    - Create `docs/rag-pipeline.md` with ingestion and retrieval pipeline walkthrough
    - Create `docs/troubleshooting.md` with common issues and solutions
    - Create `README.md` at project root with: prerequisites, quick start, environment variable reference, testing instructions
    - _Requirements: (project completeness)_

- [x] 21. End-to-end testing
  - [ ]* 21.1 Write automated end-to-end test suite
    - Implement the 11-step E2E test sequence using pytest + HTTPX against running Docker stack
    - Upload Java sample doc, wait for Indexed status, upload Spring Boot doc, verify Java still indexed
    - Ask Java HashMap question, verify citations reference the Java document
    - Ask off-topic question, verify abstained=true
    - Ask follow-up question, verify conversational context resolution
    - Delete Java doc, verify its chunks not returned in subsequent search
    - _Requirements: 18.3_

- [x] 22. Final checkpoint — all tests pass
  - Run `pytest` (unit + integration); verify all tests pass.
  - Run `docker-compose up` and verify full workflow end-to-end.
  - Verify `.env.example` is complete.
  - Ensure no hardcoded secrets in codebase.
  - Ask the user if questions arise before closing.

---

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP, but all correctness properties must be tested before claiming production-readiness.
- Each property test references its design document property number for traceability.
- Checkpoints (tasks 10, 15, 22) are integration gates — do not proceed past them with failing tests.
- The ingestion pipeline (tasks 4-9) must be complete and tested before building the RAG pipeline (tasks 11-13).
- The backend API (task 14) must be stable before building the frontend (tasks 16-18).
- All OpenAI API calls are mocked in automated tests; use `MockEmbeddingProvider` and `MockLLMProvider`.
- Docker volumes for Qdrant and PostgreSQL must persist across `docker-compose down && docker-compose up` for the persistence requirement.

---

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3", "1.4", "2.1", "2.2"] },
    { "id": 2, "tasks": ["3.1", "4.1", "4.2", "4.3"] },
    { "id": 3, "tasks": ["3.2", "3.3", "3.4", "5.1", "5.2", "7.2", "12.2"] },
    { "id": 4, "tasks": ["3.5", "4.4", "4.5", "5.3", "6.1"] },
    { "id": 5, "tasks": ["6.2", "7.1", "8.1"] },
    { "id": 6, "tasks": ["7.3", "8.2", "8.3", "8.4", "9.1"] },
    { "id": 7, "tasks": ["9.2", "11.1", "12.1", "12.3"] },
    { "id": 8, "tasks": ["9.3", "9.4", "11.2", "12.4"] },
    { "id": 9, "tasks": ["11.3", "11.4", "12.5", "12.6", "13.1"] },
    { "id": 10, "tasks": ["13.2", "13.3", "14.1"] },
    { "id": 11, "tasks": ["14.2", "14.3", "18.1"] },
    { "id": 12, "tasks": ["14.4", "18.2", "19.1"] },
    { "id": 13, "tasks": ["16.1", "19.2"] },
    { "id": 14, "tasks": ["16.2", "16.3", "17.1"] },
    { "id": 15, "tasks": ["16.4", "17.2", "17.3"] },
    { "id": 16, "tasks": ["17.4", "17.5"] },
    { "id": 17, "tasks": ["17.6", "20.1", "20.2"] },
    { "id": 18, "tasks": ["21.1"] }
  ]
}
```
