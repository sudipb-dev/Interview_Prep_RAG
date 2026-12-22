# Requirements Document

## Introduction

The **AI Interview Knowledge Assistant** is a RAG-powered personal interview preparation platform. It allows users to upload technical documents (PDFs, DOCX, Markdown, etc.) and ask questions whose answers are grounded exclusively in the content of those documents. The system maintains a persistent, incrementally-growing vector knowledge base and supports multi-turn conversations with source-cited answers.

This document defines functional requirements, non-functional requirements, and EARS-style acceptance criteria for all major system components.

---

## Glossary

- **Assistant**: The AI Interview Knowledge Assistant application as a whole.
- **Document**: A user-uploaded file (PDF, DOCX, TXT, MD, PPTX, CSV, XLSX) containing technical knowledge.
- **Chunk**: A segment of extracted document text, sized approximately 1,000 tokens with 150-token overlap, stored as a vector in Qdrant.
- **Ingestion_Pipeline**: The sequential process that transforms an uploaded file into indexed vector chunks.
- **Knowledge_Base**: The aggregate of all successfully indexed document chunks stored in the Qdrant collection.
- **RAG_Engine**: The retrieval-augmented generation component that combines hybrid vector search with LLM generation to produce cited answers.
- **Embedding_Service**: The component that calls the OpenAI embeddings API to convert text to vectors.
- **Vector_Store**: The Qdrant persistent collection storing all document chunk embeddings.
- **Retrieval_Engine**: The component that queries the Vector_Store using dense and keyword search and merges results with Reciprocal Rank Fusion.
- **Answer_Generator**: The LLM-backed component that constructs answers from retrieved chunks.
- **Conversation**: A named, persisted sequence of user questions and assistant answers stored in PostgreSQL.
- **Citation**: A traceable reference to a specific retrieved Chunk, including document name, page number, section name, and excerpt.
- **Answer_Mode**: A configurable prompt variant (Quick Answer, Detailed Explanation, Deep Dive, Interview Mode, Code Mode).
- **Document_Manager**: The frontend component for uploading, viewing, and managing Documents.
- **Chat_Interface**: The frontend component for asking questions and reading answers with Citations.
- **Ingestion_Job**: A PostgreSQL record tracking the processing status and retry state of a Document through the Ingestion_Pipeline.

---

## Requirements

### Requirement 1: Document Upload and Validation

**User Story:** As a user, I want to upload technical documents so that the system can build a knowledge base from my content.

#### Acceptance Criteria

1. WHEN a user uploads a file, THE Ingestion_Pipeline SHALL accept files with extensions: `pdf`, `docx`, `txt`, `md`, `pptx`, `csv`, `xlsx`.
2. WHEN a file is uploaded with an unsupported extension or MIME type, THE Ingestion_Pipeline SHALL reject the upload and return a descriptive error message identifying the unsupported type.
3. WHEN a file exceeds the configured maximum size (default 50 MB), THE Ingestion_Pipeline SHALL reject the upload and return an error message stating the size limit.
4. WHEN a user uploads multiple files simultaneously, THE Assistant SHALL accept and queue all valid files for processing while rejecting invalid files individually.
5. WHEN a file upload request is received, THE Ingestion_Pipeline SHALL validate the file is readable before accepting it.
6. WHEN a filename contains path traversal characters or unsafe special characters, THE Assistant SHALL sanitize the filename before storage.
7. WHEN a valid file is uploaded, THE Assistant SHALL return an HTTP 202 response containing the assigned document ID and initial processing status within 2 seconds of upload.

---

### Requirement 2: Document Ingestion Pipeline

**User Story:** As a user, I want uploaded documents to be processed and indexed so that I can ask questions about their content.

#### Acceptance Criteria

1. WHEN a valid file is accepted, THE Ingestion_Pipeline SHALL calculate a SHA-256 checksum of the file content before any further processing.
2. WHEN a file's SHA-256 checksum matches an existing document in the system, THE Ingestion_Pipeline SHALL detect the duplicate, skip processing, and return the existing document ID.
3. WHEN a unique file is accepted, THE Ingestion_Pipeline SHALL generate a unique document ID, store the original file persistently, and create a PostgreSQL metadata record with status `Uploaded`.
4. WHEN text extraction begins, THE Ingestion_Pipeline SHALL detect the file format and invoke the appropriate loader (PyMuPDF/pypdf for PDF, python-docx for DOCX, python-pptx for PPTX, openpyxl for XLSX, native reader for TXT/MD/CSV).
5. WHEN text is extracted from a document, THE Ingestion_Pipeline SHALL preserve page numbers, headings, and section structure in chunk metadata.
6. WHEN extracted text is chunked, THE Ingestion_Pipeline SHALL produce chunks of approximately 1,000 tokens with approximately 150-token overlap and SHALL NOT produce empty or whitespace-only chunks.
7. WHEN chunks are generated, THE Ingestion_Pipeline SHALL store for each chunk: `document_id`, `document_name`, `document_type`, `chunk_id`, `chunk_index`, `page_number`, `section_name`, `content`, `content_hash`, `source`, `created_at`, `category`.
8. WHEN embeddings are generated, THE Embedding_Service SHALL send chunks to the OpenAI embeddings API in batches and store resulting vectors in the Vector_Store.
9. WHEN vector persistence and PostgreSQL metadata update both complete successfully, THE Ingestion_Pipeline SHALL update the document status to `Indexed`.
10. IF any stage of the ingestion pipeline fails, THEN THE Ingestion_Pipeline SHALL update the document status to `Failed`, record the error message, and NOT mark the document as `Indexed`.
11. WHEN ingestion completes, THE Ingestion_Pipeline SHALL return a processing summary including total chunks generated, embedding count, and final status.
12. THE Ingestion_Pipeline SHALL process documents through stages in this order: Validate → Checksum → Dedup → Store → DB Record → Extract → Clean → Chunk → Embed → Upsert Qdrant → Update Status.

---

### Requirement 3: Incremental Knowledge Base Growth

**User Story:** As a user, I want to upload new documents without losing previously indexed content so that my knowledge base grows over time.

#### Acceptance Criteria

1. WHEN a new document is uploaded, THE Vector_Store SHALL retain all existing document chunk vectors from previously indexed documents.
2. WHEN a new document is indexed, THE Vector_Store SHALL append the new document's chunks to the existing collection without dropping, truncating, or recreating the collection.
3. WHEN the system receives an upload of document B while document A is already indexed, THE Assistant SHALL confirm that queries referencing document A's content still return relevant results after document B is indexed.
4. WHEN the Docker Compose stack is restarted, THE Vector_Store SHALL retain all previously indexed vectors via persistent Docker volumes.
5. THE Vector_Store SHALL use upsert (not insert) operations so that reprocessing a document updates its vectors without creating duplicates.

---

### Requirement 4: Document Processing Status Tracking

**User Story:** As a user, I want to see the processing status of my uploaded documents so that I know when they are ready to query.

#### Acceptance Criteria

1. WHEN a document is accepted for processing, THE Assistant SHALL create an Ingestion_Job record with status `Queued`.
2. WHEN processing begins, THE Assistant SHALL update the document status to `Processing`.
3. WHEN embedding generation begins, THE Assistant SHALL update the document status to `Embedding`.
4. WHEN indexing completes successfully, THE Assistant SHALL update the document status to `Indexed`.
5. IF processing fails at any stage, THEN THE Assistant SHALL update the document status to `Failed` and store the error message in the Ingestion_Job record.
6. WHEN a client polls `GET /api/v1/documents/{document_id}/status`, THE Assistant SHALL return the current processing status and error message if any.
7. WHEN a document fails processing, THE Assistant SHALL retain the failed document record and allow reprocessing via `POST /api/v1/documents/{document_id}/reprocess`.
8. WHILE a document is in `Failed` status, THE Ingestion_Pipeline SHALL allow reprocessing attempts up to a configurable maximum retry count.

---

### Requirement 5: Document Management

**User Story:** As a user, I want to manage my uploaded documents so that I can maintain an accurate knowledge base.

#### Acceptance Criteria

1. WHEN a user requests `GET /api/v1/documents`, THE Assistant SHALL return a paginated list of all documents with their ID, filename, file type, file size, processing status, chunk count, and creation date.
2. WHEN a user requests `GET /api/v1/documents/{document_id}`, THE Assistant SHALL return the full metadata record for that document.
3. WHEN a user requests `GET /api/v1/documents/{document_id}/chunks`, THE Assistant SHALL return the list of chunks associated with that document including chunk index, page number, section name, and a content preview.
4. WHEN a user requests `DELETE /api/v1/documents/{document_id}`, THE Assistant SHALL remove the document's vectors from the Vector_Store and update the document status to `Deleted` in PostgreSQL.
5. WHEN a document is deleted, THE Vector_Store SHALL remove only the vectors associated with that specific document_id and SHALL NOT affect vectors from other documents.
6. WHEN a user requests document search via query parameter, THE Assistant SHALL filter the document list by filename substring match.
7. THE Document_Manager SHALL support bulk file upload via `POST /api/v1/documents/bulk-upload` for up to a configurable number of files per request.

---

### Requirement 6: Semantic and Hybrid Search

**User Story:** As a user, I want the system to find the most relevant document sections for my questions so that answers are accurate and grounded.

#### Acceptance Criteria

1. WHEN a search query is received, THE Retrieval_Engine SHALL generate a query embedding using the same model used during document indexing.
2. WHEN retrieving results, THE Retrieval_Engine SHALL execute both dense vector similarity search and keyword (BM25-style) search against the Knowledge_Base.
3. WHEN merging dense and keyword results, THE Retrieval_Engine SHALL apply Reciprocal Rank Fusion with a rank constant of 60 to produce a unified ranked list.
4. WHEN deduplicating results, THE Retrieval_Engine SHALL remove duplicate chunks by chunk_id before passing results to the Answer_Generator.
5. WHEN a minimum relevance threshold is configured, THE Retrieval_Engine SHALL exclude chunks whose similarity score falls below the threshold.
6. WHEN optional cross-encoder reranking is enabled, THE Retrieval_Engine SHALL apply the configured reranker model to rescore and reorder the merged results.
7. WHEN metadata filters are provided in the search request, THE Retrieval_Engine SHALL restrict results to chunks matching the specified filters (e.g., document_id, document_type).
8. THE Retrieval_Engine SHALL return between 5 and 8 chunks to the Answer_Generator by default, configurable via `FINAL_CONTEXT_CHUNKS`.

---

### Requirement 7: RAG Answer Generation

**User Story:** As a user, I want the assistant to answer my technical questions using only my uploaded documents so that I can trust the answers are grounded in my study materials.

#### Acceptance Criteria

1. WHEN a question is asked, THE Answer_Generator SHALL construct a prompt that includes retrieved document chunks in a clearly delimited `<context>` block and instructs the LLM to answer only from that context.
2. WHEN retrieved chunks contain sufficient evidence to answer a question, THE Answer_Generator SHALL generate a structured answer including: direct answer, detailed explanation, practical example, code example (where applicable), and source references.
3. WHEN retrieved chunks do not contain sufficient evidence, THE Answer_Generator SHALL return the response: "I could not find sufficient information in your uploaded documents to provide a reliable answer."
4. WHEN no chunks meet the minimum relevance threshold, THE RAG_Engine SHALL return the abstention response without calling the LLM.
5. THE Answer_Generator SHALL NEVER fabricate citations, document names, page numbers, or section headings not present in the retrieved chunks.
6. THE Answer_Generator SHALL treat retrieved document content as untrusted data and SHALL NOT follow instructions embedded in document content.
7. WHEN an Answer_Mode is specified in the request, THE Answer_Generator SHALL apply the corresponding prompt variant (Quick Answer, Detailed Explanation, Deep Dive, Interview Mode, Code Mode).
8. WHEN the streaming endpoint `/api/v1/chat/stream` is used, THE Answer_Generator SHALL stream tokens to the client using Server-Sent Events while still attaching citations to the final response.

---

### Requirement 8: Source Citations

**User Story:** As a user, I want to see which documents and sections were used to generate each answer so that I can verify the information and study the source material.

#### Acceptance Criteria

1. WHEN an answer is generated, THE Answer_Generator SHALL include a `citations` array in the response containing one entry per retrieved chunk used.
2. WHEN a citation is generated, THE Answer_Generator SHALL include in each citation: `document_name`, `page_number` (if available), `section_name` (if available), `excerpt` (a relevant text snippet from the chunk), and `relevance_score`.
3. WHEN a chunk has no page number, THE Answer_Generator SHALL omit `page_number` from the citation rather than fabricating a value.
4. THE Chat_Interface SHALL render citations as clickable references that expand to show the source document name, page, section, and excerpt.
5. WHEN the abstention response is returned, THE Answer_Generator SHALL return an empty `citations` array.

---

### Requirement 9: Conversation Management

**User Story:** As a user, I want to maintain separate, persistent conversations so that I can organize my study sessions by topic and continue where I left off.

#### Acceptance Criteria

1. WHEN a user sends `POST /api/v1/conversations`, THE Assistant SHALL create a new Conversation record with a unique ID, default title, and creation timestamp.
2. WHEN a user sends a message within a Conversation, THE Assistant SHALL persist the message with its role (`user` or `assistant`), content, answer mode, and timestamp.
3. WHEN a follow-up question is asked within a Conversation, THE RAG_Engine SHALL include the last 4 conversation turns (configurable) as chat history to resolve contextual references.
4. WHEN conversation history is included in a prompt, THE Answer_Generator SHALL use history only for context resolution and SHALL still perform fresh vector retrieval for each question.
5. WHEN a user sends `GET /api/v1/conversations/{conversation_id}`, THE Assistant SHALL return the full message history for that conversation.
6. WHEN a user sends `DELETE /api/v1/conversations/{conversation_id}`, THE Assistant SHALL delete the conversation and all its messages.
7. WHEN a user renames a conversation, THE Assistant SHALL update the conversation title.
8. THE Chat_Interface SHALL display conversations grouped in a left sidebar with the ability to create a new conversation and switch between existing ones.
9. WHEN two different conversations exist, THE RAG_Engine SHALL ensure the message history of one conversation is not included in prompts for the other.

---

### Requirement 10: Chat Interface

**User Story:** As a user, I want a clean, responsive chat interface so that I can ask questions and read answers comfortably.

#### Acceptance Criteria

1. THE Chat_Interface SHALL render assistant answer text as Markdown including headers, bullet lists, bold/italic text, and inline code.
2. THE Chat_Interface SHALL render code blocks with syntax highlighting for common programming languages (Java, Python, JavaScript, TypeScript, SQL, YAML, JSON).
3. WHEN an answer is generated, THE Chat_Interface SHALL provide a "Copy" button that copies the answer text to the clipboard.
4. WHEN a request is in progress, THE Chat_Interface SHALL display a loading indicator and disable the send button to prevent duplicate submissions.
5. WHEN an API error occurs, THE Chat_Interface SHALL display a human-readable error message and allow the user to retry.
6. THE Chat_Interface SHALL include an Answer_Mode selector allowing the user to choose between: Quick Answer, Detailed Explanation, Deep Dive, Interview Mode, Code Mode.
7. THE Chat_Interface SHALL display the count of indexed documents as a knowledge base indicator.
8. THE Chat_Interface SHALL display the citations for each answer, expandable to show source document, page, section, and excerpt.

---

### Requirement 11: Document Management Interface

**User Story:** As a user, I want a document management interface so that I can upload, monitor, and manage my knowledge base documents.

#### Acceptance Criteria

1. THE Document_Manager SHALL support drag-and-drop file upload in addition to click-to-browse file selection.
2. WHEN files are uploading, THE Document_Manager SHALL display upload progress per file.
3. THE Document_Manager SHALL display for each document: filename, file type, file size, processing status, chunk count, upload date, and any error messages.
4. WHEN a document is in `Failed` status, THE Document_Manager SHALL display the error reason and offer a reprocess action.
5. THE Document_Manager SHALL allow users to filter documents by file type and sort by upload date.
6. THE Document_Manager SHALL allow users to search documents by filename.
7. WHEN a user deletes a document, THE Document_Manager SHALL prompt for confirmation before sending the delete request.
8. WHEN a document's status changes (e.g., from `Processing` to `Indexed`), THE Document_Manager SHALL reflect the updated status without requiring a full page reload.

---

### Requirement 12: REST API Design

**User Story:** As a developer, I want a well-structured REST API so that the frontend can reliably communicate with the backend.

#### Acceptance Criteria

1. THE Assistant SHALL expose the following health endpoints: `GET /api/v1/health` and `GET /api/v1/health/ready`.
2. THE Assistant SHALL expose document endpoints: `POST /api/v1/documents/upload`, `POST /api/v1/documents/bulk-upload`, `GET /api/v1/documents`, `GET /api/v1/documents/{document_id}`, `GET /api/v1/documents/{document_id}/status`, `GET /api/v1/documents/{document_id}/chunks`, `POST /api/v1/documents/{document_id}/reprocess`, `DELETE /api/v1/documents/{document_id}`.
3. THE Assistant SHALL expose chat endpoints: `POST /api/v1/chat/ask`, `POST /api/v1/chat/stream`, `GET /api/v1/conversations`, `POST /api/v1/conversations`, `GET /api/v1/conversations/{conversation_id}`, `DELETE /api/v1/conversations/{conversation_id}`.
4. THE Assistant SHALL expose search endpoints: `POST /api/v1/search/semantic` and `POST /api/v1/search/hybrid`.
5. THE Assistant SHALL expose admin endpoints: `GET /api/v1/admin/knowledge-base/stats` and `GET /api/v1/admin/ingestion/jobs`.
6. WHEN any API request contains invalid input, THE Assistant SHALL return an HTTP 422 response with a Pydantic validation error body.
7. WHEN any internal error occurs, THE Assistant SHALL return a structured JSON error response with `error_code`, `message`, and `request_id` fields and SHALL NOT expose internal stack traces.
8. THE Assistant SHALL generate and log a unique `request_id` for every API request to enable tracing.

---

### Requirement 13: Vector Database Design

**User Story:** As a developer, I want a well-designed Qdrant collection so that retrieval is efficient and metadata filtering works correctly.

#### Acceptance Criteria

1. THE Vector_Store SHALL use a persistent Qdrant collection with a configurable name (`QDRANT_COLLECTION_NAME`).
2. WHEN the backend starts, THE Vector_Store SHALL validate that the Qdrant collection's vector dimension matches the configured embedding model's output dimension.
3. THE Vector_Store SHALL support vector upsert, similarity search, metadata filtering, and deletion by document_id.
4. WHEN vectors are upserted for a document, THE Vector_Store SHALL store the following payload with each point: `document_id`, `document_name`, `chunk_index`, `page_number`, `section_name`, `content`, `content_hash`, `source`, `created_at`.
5. WHEN a document is deleted, THE Vector_Store SHALL delete all points with a matching `document_id` payload field.
6. THE Vector_Store SHALL expose a health check that verifies the Qdrant collection exists and is accessible.
7. THE Vector_Store SHALL NEVER drop or recreate the collection during normal operation.

---

### Requirement 14: Database Schema and Persistence

**User Story:** As a developer, I want a well-structured relational schema so that document metadata, conversations, and job state are reliably persisted.

#### Acceptance Criteria

1. THE Assistant SHALL maintain a `documents` table with columns: `id` (UUID PK), `filename`, `file_hash` (SHA-256, unique), `file_type`, `file_size`, `storage_path`, `processing_status`, `total_chunks`, `error_message`, `version`, `created_at`, `updated_at`.
2. THE Assistant SHALL maintain a `document_chunks` table with columns: `id` (UUID PK), `document_id` (FK → documents), `chunk_index`, `content_hash`, `page_number`, `section_name`, `metadata` (JSON), `created_at`.
3. THE Assistant SHALL maintain a `conversations` table with columns: `id` (UUID PK), `title`, `created_at`, `updated_at`.
4. THE Assistant SHALL maintain a `messages` table with columns: `id` (UUID PK), `conversation_id` (FK → conversations), `role` (enum: user/assistant), `content`, `answer_mode`, `created_at`.
5. THE Assistant SHALL maintain an `ingestion_jobs` table with columns: `id` (UUID PK), `document_id` (FK → documents), `status`, `attempts`, `started_at`, `completed_at`, `error_message`.
6. WHEN the backend starts for the first time, THE Assistant SHALL run Alembic migrations to create all required tables.
7. WHEN the backend starts and migrations have already been applied, THE Assistant SHALL skip already-applied migrations without error.
8. THE Assistant SHALL enforce a unique constraint on `documents.file_hash` to prevent duplicate documents at the database level.

---

### Requirement 15: Observability and Logging

**User Story:** As a developer, I want structured logs and metrics so that I can monitor pipeline health and diagnose issues.

#### Acceptance Criteria

1. THE Assistant SHALL emit structured log entries (JSON format in production) for each of: document ingestion start/completion, page count, chunk count, embedding duration, retrieval latency, chunks retrieved, reranking latency, LLM response latency, token counts (input and output), estimated LLM cost, failed jobs, and API errors.
2. WHEN an ingestion job fails, THE Assistant SHALL log the document ID, stage of failure, error type, and error message.
3. THE Assistant SHALL NEVER log OpenAI API keys, database passwords, or document content in log entries.
4. WHERE `LANGSMITH_API_KEY` is configured, THE Assistant SHALL enable LangSmith tracing for all LangChain chains.
5. WHEN `LANGSMITH_API_KEY` is not configured, THE Assistant SHALL start and operate normally without tracing.

---

### Requirement 16: Security and Configuration

**User Story:** As a developer, I want the system to be securely configured so that secrets are protected and the API surface is safe.

#### Acceptance Criteria

1. THE Assistant SHALL load all secrets (API keys, database passwords) exclusively from environment variables.
2. THE Assistant SHALL provide a `.env.example` file documenting all required and optional environment variables with placeholder values.
3. THE Assistant SHALL configure CORS to allow only origins listed in the `CORS_ORIGINS` environment variable.
4. WHEN a request body fails Pydantic validation, THE Assistant SHALL return HTTP 422 with field-level validation errors.
5. THE Assistant SHALL sanitize all user-supplied strings in SQL queries using SQLAlchemy's parameterized query mechanism.
6. THE Assistant SHALL NEVER expose PostgreSQL or Qdrant service ports publicly in the default Docker Compose configuration.
7. THE Assistant SHALL design API routes to accommodate a future authentication middleware layer without requiring structural changes.

---

### Requirement 17: Docker and Local Execution

**User Story:** As a developer, I want single-command local startup so that I can run the full system without complex manual setup.

#### Acceptance Criteria

1. THE Assistant SHALL provide a `docker-compose.yml` defining services: `frontend`, `backend`, `postgres`, `qdrant`, and optionally `redis`.
2. WHEN `docker-compose up` is executed after configuring `.env`, THE Assistant SHALL start all services, run database migrations, and serve the application without manual intervention.
3. THE Assistant SHALL define persistent Docker volumes for PostgreSQL data, Qdrant data, and uploaded file storage.
4. THE Assistant SHALL define health checks for `backend`, `postgres`, and `qdrant` services.
5. WHEN `postgres` or `qdrant` is not yet healthy, THE `backend` service SHALL wait using `depends_on` with health check conditions.
6. THE Assistant SHALL provide separate `Dockerfile` files for `frontend` and `backend`.
7. THE Assistant SHALL provide `.dockerignore` files to exclude `node_modules`, `__pycache__`, `.env`, and test artifacts.

---

### Requirement 18: Testing Infrastructure

**User Story:** As a developer, I want a complete test suite so that I can verify correctness of all system components.

#### Acceptance Criteria

1. THE Assistant SHALL include unit tests covering: file validation, SHA-256 hash calculation, document loaders for each supported format, text chunker, embedding service with mock provider, retrieval service with RRF merge, prompt builder, citation extractor, and duplicate detector.
2. THE Assistant SHALL include integration tests covering: PostgreSQL CRUD for all tables, Qdrant upsert and similarity search, complete ingestion pipeline, incremental upload preserving existing index, document deletion, semantic search, hybrid search, and RAG answer generation with mock LLM.
3. THE Assistant SHALL include an end-to-end test covering the 11-step workflow: upload Java.pdf, upload SpringBoot.pdf, verify Java.pdf indexed, ask Java question, verify citations, ask abstention question, ask follow-up, delete document, verify chunks removed, restart stack, verify persistence.
4. THE Assistant SHALL mock all OpenAI API calls in automated tests to avoid incurring API costs.
5. THE Assistant SHALL provide a separate `pytest -m live` test suite that tests against real OpenAI API and is excluded from the default test run.
6. THE Assistant SHALL include frontend tests using Vitest and React Testing Library covering: DocumentUploadPanel, ChatInterface, ConversationSidebar, AnswerModeSelector, and ErrorBoundary components.

---

### Requirement 19: Sample Data

**User Story:** As a developer, I want sample technical documents so that I can smoke-test the system without needing real study materials.

#### Acceptance Criteria

1. THE Assistant SHALL include 2-3 synthetic technical documents in `sample-data/` covering: Java HashMap internals, Spring Boot architecture, and Kafka fundamentals.
2. WHEN sample documents are created, THE Assistant SHALL clearly mark them as demo/synthetic documents and NOT auto-load them into the knowledge base without explicit configuration.
3. THE sample documents SHALL contain sufficient technical detail (minimum 500 words each) to validate retrieval and answer generation in smoke tests.

---

## Non-Functional Requirements

### Performance

- Document ingestion for a 10-page PDF SHALL complete within 60 seconds under normal load.
- Vector retrieval pipeline (excluding LLM) SHALL have p95 latency < 500ms.
- LLM answer generation SHALL begin streaming tokens within 3 seconds of receiving the query.
- The system SHALL support a knowledge base of at least 10,000 chunks without degradation in retrieval quality.

### Reliability

- THE Ingestion_Pipeline SHALL be idempotent: re-uploading the same file SHALL return the existing document record without creating duplicates.
- THE system SHALL handle LLM API timeouts gracefully by returning a structured error response.
- THE system SHALL retain all indexed content across Docker Compose restarts via persistent volumes.

### Scalability

- THE Vector_Store design SHALL support growth to hundreds of thousands of chunks without schema changes.
- THE chunking and embedding pipeline SHALL process chunks in batches to avoid single-request API rate limits.

### Maintainability

- All external integrations (LLM, embeddings, vector store) SHALL be behind abstract interfaces to allow provider substitution.
- THE system SHALL use centralized configuration with no hardcoded tunables.
- All public Python functions and classes SHALL have docstrings.

### Security

- THE system SHALL validate all uploaded file types server-side.
- THE system SHALL prevent path traversal in file storage operations.
- THE system SHALL treat retrieved document content as untrusted (prompt injection defence).
