# Troubleshooting

## Quick Diagnostics

```bash
# Check all service health at once
bash scripts/health_check.sh

# View logs for all services
docker-compose logs --tail=50

# View logs for a specific service
docker-compose logs backend --tail=100
docker-compose logs qdrant --tail=50
docker-compose logs postgres --tail=50
```

---

## Common Issues

### "OPENAI_API_KEY is not configured" or ingestion fails immediately

**Symptom:** Document status jumps to `failed` right after upload. Logs show key-related errors.

**Fix:** Ensure your `.env` file exists and contains a valid key:

```bash
# Check the file exists
cat .env | grep OPENAI_API_KEY

# If missing, create from example
cp .env.example .env
# Then edit .env and set OPENAI_API_KEY=sk-your-key-here
```

After editing `.env`, restart the backend:

```bash
docker-compose restart backend
```

---

### Document stuck in "Processing" or "Embedding"

**Symptom:** Status stays at `processing` or `embedding` indefinitely.

**Check the backend logs:**

```bash
docker-compose logs backend --tail=100
```

**Common causes:**

1. **OpenAI API rate limit or quota exceeded** — check the OpenAI dashboard for usage limits.
2. **Very large document** — files with hundreds of pages can take 60-90 seconds.
3. **Backend crash during pipeline** — the status won't auto-recover. Reprocess manually.

**Fix:** Reprocess the document:

```bash
curl -X POST http://localhost:8000/api/v1/documents/{id}/reprocess
```

Or via the UI: open the Documents page, find the document, click **Reprocess**.

---

### Document stuck in "Uploaded" (never starts processing)

**Symptom:** Status remains `uploaded` and never transitions to `processing`.

**Fix:** This should not happen with the synchronous pipeline. If it does, check:

```bash
docker-compose logs backend | grep "ingestion"
```

Then restart the backend service:

```bash
docker-compose restart backend
```

---

### Empty answers or unexpected abstentions

**Symptom:** Every question returns "I could not find sufficient information..."

**Possible causes:**

1. **Documents not yet indexed** — check status with:
   ```bash
   curl http://localhost:8000/api/v1/documents/{id}/status
   ```
   Wait until `status = "indexed"` before querying.

2. **Wrong knowledge base** — verify the document is indexed:
   ```bash
   curl http://localhost:8000/api/v1/admin/knowledge-base/stats
   ```
   Confirm `indexed_documents` > 0 and `qdrant_points` > 0.

3. **MIN_RELEVANCE_SCORE too high** — lower it in `.env` and restart:
   ```
   MIN_RELEVANCE_SCORE=0.0
   ```

4. **Question not covered by uploaded documents** — the abstention is correct.

---

### Qdrant connection error

**Symptom:** Backend logs show `qdrant connection refused` or health check returns `qdrant: unhealthy`.

**Check Qdrant is running:**

```bash
docker-compose ps qdrant
curl http://localhost:6333/healthz
```

**Restart Qdrant:**

```bash
docker-compose restart qdrant
```

**View the Qdrant dashboard:** http://localhost:6333/dashboard

---

### Database migration error on startup

**Symptom:** Backend fails to start with Alembic errors like `relation already exists` or `column not found`.

**Run migrations manually:**

```bash
docker-compose exec backend alembic upgrade head
```

**If the database is in a broken state**, reset it (WARNING: destroys all data):

```bash
bash scripts/reset_db.sh
```

---

### Frontend cannot reach the backend ("Network Error" or blank page)

**Symptom:** The UI loads but all API calls fail.

**Check:**

1. Backend is running: `docker-compose ps backend`
2. Backend health: `curl http://localhost:8000/api/v1/health`
3. CORS origins in `.env` include `http://localhost:3000`:
   ```
   CORS_ORIGINS=["http://localhost:3000","http://localhost:5173"]
   ```

**Fix:**

```bash
docker-compose restart backend frontend
```

---

### Port already in use

**Symptom:** `docker-compose up` fails with `Bind for 0.0.0.0:XXXX failed: port is already allocated`.

**Fix:** Edit `docker-compose.yml` and change the host port (left side of `:`):

```yaml
ports:
  - "3001:80"    # was 3000:80  → frontend now on 3001
  - "8001:8000"  # was 8000:8000 → backend now on 8001
```

---

### Duplicate document rejected (409 Conflict)

**Symptom:** Upload returns `409 Conflict` for a file you want to re-index.

**This is by design** — the system uses SHA-256 hashes to detect exact duplicates. If you modified the file, the hash will differ and it will be accepted as a new document.

If you want to replace the existing document, delete it first:

```bash
curl -X DELETE http://localhost:8000/api/v1/documents/{id}
# Then re-upload
curl -X POST http://localhost:8000/api/v1/documents/upload -F "file=@modified_file.pdf"
```

---

### High memory usage

**Symptom:** Docker Desktop shows very high memory consumption.

**Likely cause:** Qdrant and PostgreSQL default to unconstrained memory. Add resource limits to `docker-compose.yml` if needed:

```yaml
services:
  qdrant:
    deploy:
      resources:
        limits:
          memory: 1G
```

---

### Resetting all data

To start completely fresh (deletes all documents, vectors, conversations):

```bash
bash scripts/reset_db.sh
```

This stops services, removes all named volumes, and restarts everything clean.

---

## Still stuck?

1. Collect logs: `docker-compose logs > debug.log`
2. Check the readiness endpoint: `curl http://localhost:8000/api/v1/health/ready`
3. Review the structured backend logs — each request has a `request_id` field that traces through the pipeline
