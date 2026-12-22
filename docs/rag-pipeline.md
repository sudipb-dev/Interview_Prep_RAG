# RAG Pipeline

## Overview

The system uses a Retrieval-Augmented Generation (RAG) architecture with two distinct pipelines: document ingestion and query processing.

---

## Document Ingestion Pipeline

### Stage sequence

```
1. Upload received
       │
       ▼
2. FileValidator
   - Check extension ∈ {pdf, docx, txt, md, pptx, csv, xlsx}
   - Check MIME type against allowlist (python-magic)
   - Check size ≤ MAX_UPLOAD_SIZE_MB
   - Sanitize filename (strip path components, replace unsafe chars)
       │
       ▼
3. ChecksumCalculator
   - Stream file in 64 KB chunks
   - Compute SHA-256 hex digest
       │
       ▼
4. DuplicateDetector
   - Query documents.file_hash
   - Return existing document_id if found (409 Conflict)
       │
       ▼
5. StorageService
   - Write to STORAGE_PATH / document_id / sanitized_filename
   - Validate resolved path starts with STORAGE_PATH
       │
       ▼
6. DocumentRepository.create
   - Insert record with status = "uploaded"
   - Create IngestionJob record
       │
       ▼
7. DocumentLoader (format-specific)
   - PDF:  PyMuPDF — preserves page numbers
   - DOCX: python-docx — preserves heading hierarchy
   - PPTX: python-pptx — one page per slide
   - XLSX: openpyxl — one page per sheet
   - TXT/MD/CSV: native Python
   - Returns List[DocumentPage(page_number, content, section_name)]
       │
       ▼
8. TextCleaner
   - Collapse multiple spaces/newlines
   - Fix encoding issues (replace U+FFFD)
   - Strip configurable header/footer boilerplate patterns
   - Preserve structural markers (headings, section breaks)
       │
       ▼
9. DocumentChunker  [status → "processing"]
   - LangChain RecursiveCharacterTextSplitter
   - chunk_size ≈ 1000 tokens, chunk_overlap ≈ 150 tokens
   - Split priority: \n\n → \n → space
   - Assign metadata per chunk:
     document_id, document_name, document_type,
     chunk_id (UUID), chunk_index, page_number,
     section_name, content_hash (SHA-256), source, created_at
   - Drop empty/whitespace-only chunks
       │
       ▼
10. EmbeddingService  [status → "embedding"]
    - Batch chunks (up to 100 per API call)
    - Call OpenAI text-embedding-3-small (1536-dim)
    - Raise IngestionError on API failure (triggers compensation)
       │
       ▼
11. QdrantVectorStore.upsert
    - Upsert vectors with full payload
    - Point IDs scoped by document_id
       │
       ▼
12. DocumentRepository.save_chunks
    - Persist chunk records to PostgreSQL
       │
       ▼
13. IngestionJob status → "indexed"  [status → "indexed"]
```

### Failure compensation

If any stage at step 10 or later fails:
1. Delete all Qdrant points for the `document_id`
2. Mark `IngestionJob` status = `failed`
3. Mark `Document` status = `failed` with error message
4. The file remains on disk — reprocessing resumes from step 7

---

## Query Processing Pipeline

### Stage sequence

```
1. POST /api/v1/chat/ask  {query, answer_mode, conversation_id}
       │
       ▼
2. ConversationService.get_last_n_turns(HISTORY_TURNS)
   - Retrieve last N message pairs for context window
       │
       ▼
3. EmbeddingService.embed(query)
   - Single text → 1536-dim vector
       │
       ▼
4. Hybrid Retrieval
   ┌──────────────────────────┐
   │  Dense search            │   VectorStore.search(vector, top_k=RETRIEVAL_TOP_K)
   │  Keyword search          │   VectorStore.keyword_search(query_text, top_k=RETRIEVAL_TOP_K)
   └──────────────────────────┘
       │
       ▼
5. RRF Merger (k=60)
   - Score = Σ 1/(rank_i + 60) for each list
   - Merge and sort by combined score descending
       │
       ▼
6. Deduplicator
   - Remove duplicate chunk_ids
   - Keep highest-scored occurrence
       │
       ▼
7. ThresholdFilter
   - Drop chunks with score < MIN_RELEVANCE_SCORE
   - If 0 chunks remain → ABSTAIN (skip steps 8-10)
       │
       ▼
8. Select top FINAL_CONTEXT_CHUNKS (default: 6)
       │
       ▼
9. ContextBuilder
   - Format each chunk as:
     [Source: {document_name}, Page: {page_number}, Section: {section_name}]
     {content}
   - Wrap all chunks in <context>...</context>
       │
       ▼
10. PromptBuilder
    - Assemble system prompt with:
      - Rules: answer only from context, cite sources, acknowledge uncertainty
      - Per-mode instruction (quick / detailed / deep_dive / interview / code)
      - <context> block
    - Build messages list: [system] + [history pairs] + [user query]
       │
       ▼
11. LLM.generate(messages)
    - OpenAI Chat Completion API
    - Model: OPENAI_MODEL (default gpt-4o-mini)
    - Log prompt_tokens, completion_tokens, estimated cost
       │
       ▼
12. CitationExtractor
    - Build List[Citation] from retrieved_chunks only
    - Fields: document_name, page_number, section_name, excerpt, relevance_score
    - Validation: every citation document_name must exist in retrieved_chunks
       │
       ▼
13. ConversationService.save_message (user), save_message (assistant + citations)
       │
       ▼
14. Return ChatResponse
```

---

## Abstention

When `ThresholdFilter` produces zero chunks (step 7):

- LLM is **not called**
- Response answer is set to:
  > "I could not find sufficient information in your uploaded documents to provide a reliable answer."
- `citations = []`
- `abstained = true`

This prevents hallucinated answers when documents don't cover the question.

---

## Citation Guarantee

Citations are always derived from the `retrieved_chunks` list passed to `CitationExtractor`. The extractor validates that every `document_name` in its output exists in the input list. The LLM never contributes document names, page numbers, or section headings to the citation list.

---

## Hybrid Search and RRF

The Reciprocal Rank Fusion formula used in step 5:

```
score(d) = Σ_i  1 / (k + rank_i(d))
```

where `k = 60` and `rank_i(d)` is the 1-based rank of document `d` in list `i`.

RRF balances precision (dense semantic search) with recall (keyword search), making retrieval robust to both vocabulary mismatch and semantic drift.

---

## Configuration Reference

| Variable | Default | Effect on Pipeline |
|---|---|---|
| `CHUNK_SIZE` | 1000 | Approximate token budget per chunk |
| `CHUNK_OVERLAP` | 150 | Overlap between consecutive chunks |
| `RETRIEVAL_TOP_K` | 10 | Candidates fetched per search type |
| `FINAL_CONTEXT_CHUNKS` | 6 | Chunks sent to LLM after RRF + filter |
| `MIN_RELEVANCE_SCORE` | 0.0 | Threshold below which chunks are dropped |
| `RERANKING_ENABLED` | false | Adds cross-encoder reranking after RRF |
| `HISTORY_TURNS` | 4 | Number of prior Q&A pairs included in context |
