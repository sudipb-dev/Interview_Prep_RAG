# API Guide

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

Not required in the default local configuration.

---

## Document Endpoints

### Upload a document

```bash
POST /api/v1/documents/upload
```

```bash
# Single file
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@Java_Notes.pdf" \
  -F "category=java"
```

**Response `202 Accepted`:**
```json
{
  "document_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "filename": "Java_Notes.pdf",
  "status": "uploaded",
  "message": "Document accepted for processing"
}
```

**Error responses:**
- `409 Conflict` — duplicate file (same SHA-256 hash already indexed)
- `422 Unprocessable Entity` — invalid file type or size exceeds limit

---

### Poll processing status

```bash
GET /api/v1/documents/{id}/status
```

```bash
curl http://localhost:8000/api/v1/documents/3fa85f64/status
```

**Response `200 OK`:**
```json
{
  "document_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "status": "indexed",
  "total_chunks": 142,
  "error_message": null
}
```

Status values: `uploaded` → `processing` → `embedding` → `indexed` | `failed`

Poll every 3 seconds until status is `indexed` or `failed`.

---

### List documents

```bash
GET /api/v1/documents?page=1&page_size=20&status=indexed&file_type=pdf
```

**Response `200 OK`:**
```json
{
  "documents": [
    {
      "document_id": "3fa85f64-...",
      "filename": "Java_Notes.pdf",
      "file_type": "pdf",
      "file_size_bytes": 1048576,
      "status": "indexed",
      "total_chunks": 142,
      "created_at": "2026-01-15T10:30:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 20
}
```

---

### Delete a document

```bash
DELETE /api/v1/documents/{id}
```

Deletes the document record, all associated chunks in PostgreSQL, and all vector points in Qdrant.

**Response `200 OK`:**
```json
{
  "document_id": "3fa85f64-...",
  "message": "Document deleted successfully"
}
```

---

### Reprocess a failed document

```bash
POST /api/v1/documents/{id}/reprocess
```

Only valid for documents in `failed` status. Clears partial vectors and re-runs the full pipeline.

**Response `202 Accepted`:**
```json
{
  "document_id": "3fa85f64-...",
  "message": "Reprocessing started"
}
```

---

## Chat Endpoints

### Ask a question

```bash
POST /api/v1/chat/ask
```

```bash
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How does HashMap handle collisions?",
    "answer_mode": "detailed",
    "conversation_id": "optional-existing-conv-id"
  }'
```

**Response `200 OK`:**
```json
{
  "answer": "HashMap handles collisions using a technique called...",
  "citations": [
    {
      "document_name": "Java_Notes.pdf",
      "page_number": 12,
      "section_name": "HashMap Internals",
      "excerpt": "When two keys hash to the same bucket...",
      "relevance_score": 0.87
    }
  ],
  "conversation_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "abstained": false,
  "answer_mode": "detailed"
}
```

**Abstained response** (no relevant content found):
```json
{
  "answer": "I could not find sufficient information in your uploaded documents to provide a reliable answer.",
  "citations": [],
  "abstained": true
}
```

---

### Streaming response (SSE)

```bash
POST /api/v1/chat/stream
```

Same request body as `/chat/ask`. Returns a `text/event-stream` response. Each event contains a token chunk:

```
data: {"token": "HashMap", "done": false}
data: {"token": " handles", "done": false}
data: {"citations": [...], "done": true}
```

---

## Conversation Endpoints

### Create a conversation

```bash
POST /api/v1/conversations
```

```json
{ "title": "Java Collections Study" }
```

### List conversations

```bash
GET /api/v1/conversations
```

### Get conversation with messages

```bash
GET /api/v1/conversations/{id}
```

### Delete a conversation

```bash
DELETE /api/v1/conversations/{id}
```

---

## Search Endpoints

### Semantic search

```bash
POST /api/v1/search/semantic
```

```json
{
  "query": "load factor threshold",
  "top_k": 5,
  "document_id": "optional-filter"
}
```

### Hybrid search (dense + keyword)

```bash
POST /api/v1/search/hybrid
```

Same body as semantic search. Uses RRF to merge dense and keyword results.

---

## Admin Endpoints

### Knowledge base statistics

```bash
GET /api/v1/admin/knowledge-base/stats
```

```json
{
  "total_documents": 7,
  "total_chunks": 843,
  "indexed_documents": 6,
  "failed_documents": 1,
  "qdrant_points": 843
}
```

### Ingestion job history

```bash
GET /api/v1/admin/ingestion/jobs?status=failed&page=1
```

---

## Health Endpoints

### Liveness

```bash
GET /api/v1/health
```

Returns `200 OK` if the FastAPI process is running.

### Readiness

```bash
GET /api/v1/health/ready
```

Returns `200 OK` only when PostgreSQL and Qdrant connections are both healthy.

```json
{
  "status": "ready",
  "postgres": "healthy",
  "qdrant": "healthy"
}
```

Returns `503 Service Unavailable` if any dependency is down.

---

## Answer Modes

| Value | Description |
|---|---|
| `quick` | 1-2 minute interview-ready answer |
| `detailed` | Comprehensive explanation with examples (default) |
| `deep_dive` | Internals, architecture, edge cases |
| `interview` | Structured for speaking in an interview |
| `code` | Implementation-focused with code examples |

---

## Common Error Responses

All errors follow a standard schema:

```json
{
  "error": "DocumentNotFoundError",
  "message": "Document 3fa85f64 not found",
  "request_id": "01ARZ3NDEKTSV4RRFFQ69G5FAV"
}
```

| HTTP Status | Meaning |
|---|---|
| `400` | Bad request (malformed body) |
| `404` | Resource not found |
| `409` | Conflict (duplicate document) |
| `422` | Validation error (file type, size, schema) |
| `500` | Internal server error |
| `503` | Service unavailable (dependency down) |
