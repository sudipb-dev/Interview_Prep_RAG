# Testing Guide — AI Interview Knowledge Assistant

A complete step-by-step guide covering every layer of the application:
automated unit tests, integration tests, manual API tests, frontend smoke
tests, and an end-to-end walkthrough using the real running application.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Environment Setup for Testing](#2-environment-setup-for-testing)
3. [Unit Tests — No Services Required](#3-unit-tests--no-services-required)
4. [Integration Tests — With Docker Stack](#4-integration-tests--with-docker-stack)
5. [Manual API Testing with curl](#5-manual-api-testing-with-curl)
6. [Manual API Testing with Swagger UI](#6-manual-api-testing-with-swagger-ui)
7. [Frontend Smoke Testing](#7-frontend-smoke-testing)
8. [End-to-End Application Walkthrough](#8-end-to-end-application-walkthrough)
9. [Test Coverage Reference](#9-test-coverage-reference)
10. [Running the Full Test Suite](#10-running-the-full-test-suite)

---

## 1. Prerequisites

### For unit tests only (no Docker required)

- Python 3.12+ installed (`py --version` on Windows, `python3 --version` on Mac/Linux)
- Run from the `backend/` directory

### For integration and E2E tests

- Docker Desktop running
- A valid `.env` file with `OPENAI_API_KEY` set
- The full Docker Compose stack started (`docker-compose up --build`)

### For API testing with curl

- `curl` installed (built-in on Mac/Linux; Git Bash or WSL on Windows)
- Application running at `http://localhost:8000`

---

## 2. Environment Setup for Testing

### Clone and configure

```bash
git clone https://github.com/sudipb-dev/Interview_Prep_RAG.git
cd Interview_Prep_RAG

# Copy the example environment file
cp .env.example .env
```

Open `.env` and set the required value:

```env
OPENAI_API_KEY=sk-your-openai-api-key-here
```

> **Unit tests do not require an API key** — they use mock providers.
> An API key is only needed for integration tests and E2E testing.

### Install Python test dependencies locally (for unit tests without Docker)

```bash
cd backend
pip install pytest pytest-asyncio hypothesis
# Or install all requirements:
pip install -r requirements.txt
```

---

## 3. Unit Tests — No Services Required

Unit tests run entirely in-process with mock providers. They do **not** require
Docker, PostgreSQL, Qdrant, or an OpenAI API key.

### Run all unit tests

```bash
# From the backend/ directory
cd backend

# Windows (py launcher)
py -m pytest tests/unit/ -v

# Mac / Linux
python -m pytest tests/unit/ -v
```

### Expected output

```
========================= test session starts ==========================
collected 69 items

tests/unit/test_checksum.py::TestCalculateSha256::test_known_hash PASSED
tests/unit/test_checksum.py::TestCalculateSha256::test_deterministic PASSED
tests/unit/test_checksum.py::TestCalculateSha256::test_different_content_different_hash PASSED
tests/unit/test_checksum.py::TestCalculateSha256::test_returns_64_char_hex_string PASSED
tests/unit/test_checksum.py::TestCalculateSha256::test_large_content PASSED
tests/unit/test_citation_extractor.py::TestCitationExtractor::test_empty_results_returns_empty PASSED
...
========================= 69 passed in 4.10s ===========================
```

All 69 tests should pass in under 10 seconds.

### Run a specific test file

```bash
py -m pytest tests/unit/test_rrf_merger.py -v
py -m pytest tests/unit/test_file_validator.py -v
py -m pytest tests/unit/test_citation_extractor.py -v
```

### Run a specific test class or function

```bash
# Run one test class
py -m pytest tests/unit/test_rrf_merger.py::TestMergeRRF -v

# Run one test function
py -m pytest tests/unit/test_checksum.py::TestCalculateSha256::test_deterministic -v
```

### Run tests with short output (less verbose)

```bash
py -m pytest tests/unit/ --tb=short -q
```

### What each unit test file covers

| Test File | What It Validates |
|---|---|
| `test_checksum.py` | SHA-256 hash determinism, correct length, large file handling |
| `test_file_validator.py` | Extension allowlist, size limits, filename sanitization, path traversal |
| `test_rrf_merger.py` | RRF score formula, rank merging, deduplication by chunk_id |
| `test_citation_extractor.py` | Citations from retrieved chunks only, no fabrication, deduplication |
| `test_mock_embedding.py` | Deterministic vectors, correct dimensions, L2 normalization |
| `test_text_cleaner.py` | Whitespace normalization, smart quote replacement, boilerplate removal |

---

## 4. Integration Tests — With Docker Stack

Integration tests require the full Docker Compose stack to be running.

### Start the stack

```bash
# From the project root
docker-compose up --build -d

# Wait for all services to be healthy (~30 seconds on first run)
docker-compose ps
```

All services should show `healthy` or `running`.

### Run integration tests inside the backend container

```bash
docker-compose exec backend pytest tests/integration/ -v
```

> **Note:** Integration tests require a live PostgreSQL and Qdrant connection.
> They are marked with `@pytest.mark.integration`.

### Run all tests (unit + integration) inside Docker

```bash
docker-compose exec backend pytest tests/ -v
```

### Run only unit tests inside Docker (no DB/Qdrant needed)

```bash
docker-compose exec backend pytest tests/unit/ -v -m unit
```

---

## 5. Manual API Testing with curl

Start the application first:

```bash
docker-compose up --build
```

### 5.1 Health Checks

**Liveness check** — always returns 200 if the app is running:

```bash
curl -s http://localhost:8000/api/v1/health | python -m json.tool
```

Expected response:
```json
{
  "status": "ok",
  "timestamp": "2025-01-15T10:30:00.000000+00:00"
}
```

**Readiness check** — verifies PostgreSQL and Qdrant are connected:

```bash
curl -s http://localhost:8000/api/v1/health/ready | python -m json.tool
```

Expected response (200):
```json
{
  "status": "ready",
  "postgres": "ok",
  "qdrant": "ok",
  "detail": null
}
```

If you get `503`, check `docker-compose ps` and ensure all services are healthy.

---

### 5.2 Upload a Document

**Upload a sample document:**

```bash
curl -s -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@sample-data/java-hashmap-internals.md" | python -m json.tool
```

Expected response (202):
```json
{
  "document_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "filename": "java-hashmap-internals.md",
  "status": "uploaded",
  "message": "Document uploaded and queued for ingestion"
}
```

Save the `document_id` — you'll need it for the next steps.

---

### 5.3 Poll Processing Status

Replace `{DOC_ID}` with the actual UUID from the upload response:

```bash
DOC_ID="3fa85f64-5717-4562-b3fc-2c963f66afa6"

curl -s http://localhost:8000/api/v1/documents/$DOC_ID/status | python -m json.tool
```

Poll every few seconds until `status` reaches `indexed`:

```json
{
  "document_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "status": "indexed",
  "total_chunks": 12,
  "error_message": null
}
```

Status progression: `uploaded` → `processing` → `embedding` → **`indexed`**

---

### 5.4 List All Documents

```bash
curl -s "http://localhost:8000/api/v1/documents" | python -m json.tool
```

Filter by status:

```bash
curl -s "http://localhost:8000/api/v1/documents?status=indexed" | python -m json.tool
```

Search by filename:

```bash
curl -s "http://localhost:8000/api/v1/documents?search=hashmap" | python -m json.tool
```

---

### 5.5 Ask a Question (RAG)

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How does HashMap handle collisions in Java?",
    "answer_mode": "detailed"
  }' | python -m json.tool
```

Expected response:
```json
{
  "answer": "HashMap handles collisions using a technique called separate chaining...",
  "citations": [
    {
      "document_name": "java-hashmap-internals.md",
      "page_number": 1,
      "section_name": "Collision Resolution",
      "excerpt": "When two keys hash to the same bucket...",
      "relevance_score": 0.891
    }
  ],
  "answer_mode": "detailed",
  "conversation_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "abstained": false,
  "token_usage": {
    "prompt_tokens": 850,
    "completion_tokens": 320,
    "total_tokens": 1170
  }
}
```

**Key things to verify:**
- `abstained` is `false` — the system found relevant content
- `citations` array is non-empty with real document names
- `answer` contains substantive technical content

---

### 5.6 Test Abstention (Question Outside the Knowledge Base)

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the best recipe for chocolate cake?",
    "answer_mode": "quick"
  }' | python -m json.tool
```

Expected response:
```json
{
  "answer": "I could not find sufficient information in your uploaded documents to provide a reliable answer.",
  "citations": [],
  "abstained": true
}
```

The system must abstain — it should **not** make something up.

---

### 5.7 Follow-up Questions (Conversation Context)

First question — note the `conversation_id` returned:

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Explain Java HashMap",
    "answer_mode": "quick"
  }' | python -m json.tool
```

Follow-up using the same `conversation_id`:

```bash
CONV_ID="<paste conversation_id from above>"

curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d "{
    \"query\": \"What happens when the load factor threshold is reached?\",
    \"conversation_id\": \"$CONV_ID\",
    \"answer_mode\": \"detailed\"
  }" | python -m json.tool
```

The second answer should reference HashMap context — the system understands
the follow-up is about the same topic.

---

### 5.8 Different Answer Modes

Test all 5 answer modes on the same question:

```bash
for MODE in quick detailed deep_dive interview code; do
  echo "=== Mode: $MODE ==="
  curl -s -X POST http://localhost:8000/api/v1/chat/ask \
    -H "Content-Type: application/json" \
    -d "{\"query\": \"What is a Java HashMap?\", \"answer_mode\": \"$MODE\"}" \
    | python -c "import sys,json; d=json.load(sys.stdin); print(d['answer'][:200])"
  echo ""
done
```

Each mode should produce a differently structured response.

---

### 5.9 Semantic Search (Direct)

```bash
curl -s -X POST http://localhost:8000/api/v1/search/semantic \
  -H "Content-Type: application/json" \
  -d '{
    "query": "load factor rehashing",
    "top_k": 5
  }' | python -m json.tool
```

---

### 5.10 Hybrid Search

```bash
curl -s -X POST http://localhost:8000/api/v1/search/hybrid \
  -H "Content-Type: application/json" \
  -d '{
    "query": "HashMap default capacity 16",
    "top_k": 5
  }' | python -m json.tool
```

---

### 5.11 Upload Multiple Sample Documents and Verify Incremental Indexing

Upload all three sample documents:

```bash
bash scripts/ingest_samples.sh
```

After all three are `indexed`, check the knowledge base stats:

```bash
curl -s http://localhost:8000/api/v1/admin/knowledge-base/stats | python -m json.tool
```

Expected:
```json
{
  "total_documents": 3,
  "indexed_documents": 3,
  "failed_documents": 0,
  "total_chunks": 36,
  "collection_name": "interview_knowledge",
  "qdrant_points": 36
}
```

Now ask a question that spans two different documents:

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How does Spring Boot auto-configuration compare to Kafka consumer groups?",
    "answer_mode": "detailed"
  }' | python -m json.tool
```

Verify the `citations` array references both `spring-boot-architecture.md` and `kafka-fundamentals.md`.

---

### 5.12 Test Duplicate Detection

Upload the same file twice:

```bash
# First upload
curl -s -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@sample-data/java-hashmap-internals.md" | python -m json.tool

# Second upload of the same file — should return 409 Conflict
curl -s -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@sample-data/java-hashmap-internals.md" \
  -w "\nHTTP Status: %{http_code}\n"
```

Expected: HTTP `409 Conflict` with `"error_code": "DUPLICATE_DOCUMENT"`.

---

### 5.13 Delete a Document and Verify Vectors Are Removed

```bash
DOC_ID="<id of java-hashmap-internals document>"

# Delete it
curl -s -X DELETE http://localhost:8000/api/v1/documents/$DOC_ID | python -m json.tool

# Verify it's gone from the list
curl -s "http://localhost:8000/api/v1/documents?search=hashmap" | python -m json.tool

# Ask a HashMap question — should now abstain (vectors removed)
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "How does HashMap handle collisions?"}' \
  | python -c "import sys,json; d=json.load(sys.stdin); print('Abstained:', d['abstained'])"
```

Expected: `Abstained: True` — the chunks are no longer in Qdrant.

---

### 5.14 Test Data Persistence After Restart

```bash
# Note how many documents are indexed
curl -s http://localhost:8000/api/v1/admin/knowledge-base/stats \
  | python -c "import sys,json; d=json.load(sys.stdin); print('Indexed:', d['indexed_documents'], '| Chunks:', d['qdrant_points'])"

# Restart the entire stack (volumes are preserved)
docker-compose down
docker-compose up -d

# Wait ~30 seconds for services to become healthy, then check again
curl -s http://localhost:8000/api/v1/admin/knowledge-base/stats \
  | python -c "import sys,json; d=json.load(sys.stdin); print('Indexed:', d['indexed_documents'], '| Chunks:', d['qdrant_points'])"
```

The counts must be **identical** before and after restart.

---

## 6. Manual API Testing with Swagger UI

The interactive API documentation is available at:

```
http://localhost:8000/api/docs
```

### Step-by-step walkthrough

1. Open http://localhost:8000/api/docs in your browser
2. You'll see all endpoints grouped by tag: **Health**, **Documents**, **Chat**, **Conversations**, **Search**, **Admin**

**Test the health endpoint:**
1. Expand **Health** → `GET /api/v1/health/ready`
2. Click **Try it out** → **Execute**
3. Verify `200` response with `"status": "ready"`

**Upload a document:**
1. Expand **Documents** → `POST /api/v1/documents/upload`
2. Click **Try it out**
3. Click **Choose File** and select any PDF or Markdown file
4. Click **Execute**
5. Note the `document_id` in the response

**Ask a question:**
1. Expand **Chat** → `POST /api/v1/chat/ask`
2. Click **Try it out**
3. In the request body, enter:
   ```json
   {
     "query": "Explain the concept you just uploaded about",
     "answer_mode": "detailed"
   }
   ```
4. Click **Execute**
5. Verify `abstained: false` and non-empty `citations`

---

## 7. Frontend Smoke Testing

### Via the UI (manual)

Open http://localhost:3000 and walk through these scenarios:

#### Document Manager (`/documents`)

| Step | Action | Expected Result |
|---|---|---|
| 1 | Open http://localhost:3000/documents | Documents page loads, stats bar visible |
| 2 | Drag a PDF onto the upload zone | File appears in upload list with progress bar |
| 3 | Wait 10-30 seconds | Status badge changes to `indexed` (auto-polls) |
| 4 | Use the search input | List filters by filename in real time |
| 5 | Use the status filter dropdown | Only selected status documents shown |
| 6 | Click **Delete** on a document | Confirmation dialog appears |
| 7 | Confirm deletion | Document disappears from list |

#### Chat Interface (`/chat`)

| Step | Action | Expected Result |
|---|---|---|
| 1 | Open http://localhost:3000/chat | Left sidebar shows conversations, knowledge base count |
| 2 | Click **+ New Conversation** | New conversation created, navigated to it |
| 3 | Select answer mode from dropdown | Mode selector shows all 5 options |
| 4 | Type a question and press Enter | Loading dots appear, then answer renders |
| 5 | Verify answer renders as Markdown | Headers, bullet points, code blocks render correctly |
| 6 | Expand a source citation | Excerpt text, page number, section appear |
| 7 | Click **Copy** on the answer | Answer copied to clipboard |
| 8 | Type a follow-up question | Context from previous turn is used |
| 9 | Click **✕** next to a conversation | Conversation deleted from sidebar |

### Via automated frontend tests

```bash
# Inside the frontend container
docker-compose exec frontend npm test

# Or locally from frontend/
cd frontend
npm test
```

---

## 8. End-to-End Application Walkthrough

This is the full 15-step manual test sequence that validates the complete
application from a fresh start.

### Setup: fresh start

```bash
# If you have existing data, reset first
bash scripts/reset_db.sh   # type "yes" when prompted

# Start the stack
docker-compose up --build -d

# Wait for healthy status
docker-compose ps
```

### Step 1 — Verify the application is ready

```bash
curl -s http://localhost:8000/api/v1/health/ready | python -m json.tool
```

✅ Expected: `"status": "ready"`, both `postgres` and `qdrant` are `"ok"`

---

### Step 2 — Upload Document A (HashMap)

```bash
RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@sample-data/java-hashmap-internals.md")
echo $RESPONSE | python -m json.tool
DOC_A=$(echo $RESPONSE | python -c "import sys,json; print(json.load(sys.stdin)['document_id'])")
echo "Document A ID: $DOC_A"
```

✅ Expected: `status: "uploaded"`, valid UUID for document_id

---

### Step 3 — Wait for Document A to be indexed

```bash
# Poll until indexed (up to 60 seconds)
for i in $(seq 1 12); do
  STATUS=$(curl -s http://localhost:8000/api/v1/documents/$DOC_A/status \
    | python -c "import sys,json; print(json.load(sys.stdin)['status'])")
  echo "Attempt $i: $STATUS"
  if [ "$STATUS" = "indexed" ]; then break; fi
  sleep 5
done
```

✅ Expected: Final status is `indexed`

---

### Step 4 — Upload Document B (Spring Boot) — incremental test

```bash
RESPONSE=$(curl -s -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@sample-data/spring-boot-architecture.md")
DOC_B=$(echo $RESPONSE | python -c "import sys,json; print(json.load(sys.stdin)['document_id'])")
echo "Document B ID: $DOC_B"

# Wait for indexing
sleep 20

curl -s http://localhost:8000/api/v1/documents/$DOC_B/status | python -m json.tool
```

✅ Expected: Document B status is `indexed`

---

### Step 5 — Verify Document A is STILL indexed (incremental preservation)

```bash
curl -s http://localhost:8000/api/v1/documents/$DOC_A/status \
  | python -c "import sys,json; d=json.load(sys.stdin); print('Doc A status:', d['status'], '| Chunks:', d['total_chunks'])"
```

✅ Expected: Document A is still `indexed` with its original chunk count

---

### Step 6 — Ask a question about Document A

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the default load factor of a Java HashMap and why was it chosen?",
    "answer_mode": "detailed"
  }' | python -m json.tool
```

✅ Expected:
- `abstained: false`
- `citations` array contains `java-hashmap-internals.md`
- Answer mentions `0.75` load factor

---

### Step 7 — Verify source citations are from real chunks

From the response in Step 6:
- `citations[0].document_name` must be `"java-hashmap-internals.md"` (not invented)
- `citations[0].page_number` must be a real number, not null guessed value
- `citations[0].excerpt` must contain actual text from the document

✅ Check these values are real and not fabricated.

---

### Step 8 — Test abstention

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the main differences between React and Angular?",
    "answer_mode": "quick"
  }' | python -c "import sys,json; d=json.load(sys.stdin); print('Abstained:', d['abstained'], '| Answer:', d['answer'][:100])"
```

✅ Expected: `Abstained: True` — React/Angular is not in the uploaded documents

---

### Step 9 — Test follow-up question (conversation context)

```bash
# First turn
TURN1=$(curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "Explain Java HashMap", "answer_mode": "quick"}')
CONV_ID=$(echo $TURN1 | python -c "import sys,json; print(json.load(sys.stdin)['conversation_id'])")
echo "Conversation ID: $CONV_ID"

# Second turn — follow-up without repeating "HashMap"
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d "{
    \"query\": \"How does collision handling work in it?\",
    \"conversation_id\": \"$CONV_ID\",
    \"answer_mode\": \"quick\"
  }" | python -c "import sys,json; d=json.load(sys.stdin); print('Answer:', d['answer'][:200])"
```

✅ Expected: The follow-up answer is about HashMap collision handling (uses context from turn 1)

---

### Step 10 — Verify conversation history is persisted

```bash
curl -s http://localhost:8000/api/v1/conversations/$CONV_ID | python -m json.tool
```

✅ Expected: `messages` array has 4 entries (2 user + 2 assistant from turns 1 and 2)

---

### Step 11 — Delete Document A and verify vectors are removed

```bash
# Delete Document A
curl -s -X DELETE http://localhost:8000/api/v1/documents/$DOC_A | python -m json.tool

# Ask a HashMap question — should now abstain
sleep 2
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the default capacity of Java HashMap?"}' \
  | python -c "import sys,json; d=json.load(sys.stdin); print('Abstained:', d['abstained'])"
```

✅ Expected: `Abstained: True` — HashMap chunks removed from Qdrant

✅ Also verify: Document B (Spring Boot) still works:

```bash
curl -s -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is Spring Boot auto-configuration?"}' \
  | python -c "import sys,json; d=json.load(sys.stdin); print('Abstained:', d['abstained'], '| Citation:', d['citations'][0]['document_name'] if d['citations'] else 'none')"
```

✅ Expected: `Abstained: False` — Document B (Spring Boot) is unaffected

---

### Step 12 — Test data persistence across Docker restart

```bash
# Note current state
echo "=== Before restart ==="
curl -s http://localhost:8000/api/v1/admin/knowledge-base/stats \
  | python -c "import sys,json; d=json.load(sys.stdin); print(f'Documents: {d[\"indexed_documents\"]} | Chunks: {d[\"qdrant_points\"]}')"

# Restart the stack
docker-compose down
docker-compose up -d

# Wait for services to come back up
echo "Waiting for services..."
sleep 40

# Verify data is still there
echo "=== After restart ==="
curl -s http://localhost:8000/api/v1/admin/knowledge-base/stats \
  | python -c "import sys,json; d=json.load(sys.stdin); print(f'Documents: {d[\"indexed_documents\"]} | Chunks: {d[\"qdrant_points\"]}')"
```

✅ Expected: Counts are **identical** before and after restart

---

### Step 13 — Reprocess a failed document (optional)

To test reprocessing, you can simulate a failure by using a corrupt file or
temporarily stopping the backend mid-ingest. For a simple test:

```bash
# Reprocess an existing indexed document (forces re-indexing)
curl -s -X POST http://localhost:8000/api/v1/documents/$DOC_B/reprocess | python -m json.tool
```

✅ Expected: `status: "indexed"` after reprocessing completes

---

### Step 14 — Upload via bulk endpoint

```bash
curl -s -X POST http://localhost:8000/api/v1/documents/bulk \
  -F "files=@sample-data/kafka-fundamentals.md" \
  -F "files=@sample-data/spring-boot-architecture.md" \
  | python -m json.tool
```

✅ Expected: `accepted` array with 2 entries (or 1 accepted + 1 duplicate if already uploaded)

---

### Step 15 — Final knowledge base verification

```bash
curl -s http://localhost:8000/api/v1/admin/knowledge-base/stats | python -m json.tool
```

✅ Expected: All indexed documents and qdrant_points counts match (Qdrant and PostgreSQL are in sync)

---

## 9. Test Coverage Reference

### What is tested automatically

| Component | Test Type | Covered |
|---|---|---|
| SHA-256 checksum | Unit | ✅ |
| File extension validation | Unit | ✅ |
| File size validation | Unit | ✅ |
| Filename sanitization (path traversal) | Unit | ✅ |
| MIME type detection | Unit | ✅ |
| Text cleaning (whitespace, encoding) | Unit | ✅ |
| Boilerplate removal | Unit | ✅ |
| RRF score formula | Unit | ✅ |
| RRF merge + sort order | Unit | ✅ |
| Deduplication by chunk_id | Unit | ✅ |
| Citation subset invariant (no fabrication) | Unit | ✅ |
| Citation excerpt truncation | Unit | ✅ |
| Mock embedding determinism | Unit | ✅ |
| Mock embedding L2 normalization | Unit | ✅ |
| OpenAI API integration | Live (manual) | 🔑 Requires API key |
| Qdrant upsert / search | Integration | 🐳 Requires Docker |
| PostgreSQL CRUD | Integration | 🐳 Requires Docker |
| Full ingestion pipeline | Integration | 🐳 Requires Docker |
| RAG answer generation | Integration | 🐳 Requires Docker |
| Conversation history | Integration | 🐳 Requires Docker |
| Incremental indexing | E2E (manual) | 🐳 Requires Docker |
| Persistence after restart | E2E (manual) | 🐳 Requires Docker |
| Abstention | E2E (manual) | 🐳 Requires Docker |
| Citation accuracy | E2E (manual) | 🐳 Requires Docker |

### What is intentionally NOT tested automatically

- OpenAI API responses (non-deterministic, requires paid key)
- Qdrant HNSW recall quality (benchmark-level, not unit-testable)
- Browser rendering of Markdown (requires browser automation)

---

## 10. Running the Full Test Suite

### One-command test run (inside Docker)

```bash
# Start the stack if not already running
docker-compose up -d

# Run all automated tests
docker-compose exec backend pytest tests/ -v --tb=short

# Run frontend tests
docker-compose exec frontend npm test -- --run
```

### Local unit tests only (fastest, no Docker)

```bash
cd backend
py -m pytest tests/unit/ -v         # Windows
python -m pytest tests/unit/ -v     # Mac / Linux
```

### Generate a coverage report

```bash
# Inside Docker
docker-compose exec backend pytest tests/unit/ --cov=app --cov-report=term-missing

# Locally
cd backend
py -m pytest tests/unit/ --cov=app --cov-report=html
# Then open htmlcov/index.html in a browser
```

### Run tests by marker

```bash
# Unit tests only (fast, no services)
pytest -m unit -v

# Integration tests only (requires running services)
pytest -m integration -v

# Skip live tests (which require real API keys)
pytest -m "not live" -v
```

---

## Quick Reference Card

```bash
# Health check
curl http://localhost:8000/api/v1/health/ready

# Upload a document
curl -X POST http://localhost:8000/api/v1/documents/upload -F "file=@your-file.pdf"

# Check status
curl http://localhost:8000/api/v1/documents/{id}/status

# Ask a question
curl -X POST http://localhost:8000/api/v1/chat/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "Your question here", "answer_mode": "detailed"}'

# Knowledge base stats
curl http://localhost:8000/api/v1/admin/knowledge-base/stats

# Run unit tests (local)
cd backend && py -m pytest tests/unit/ -v

# Interactive API docs
open http://localhost:8000/api/docs
```

---

*For issues not covered here, see [`troubleshooting.md`](troubleshooting.md)*
