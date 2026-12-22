# Security Standards

## Secrets Management

- All secrets (API keys, DB passwords, credentials) are loaded from environment variables only.
- Never hard-code secrets in source code or configuration files.
- Provide `.env.example` with placeholder values and documentation.
- `.env` is listed in `.gitignore` and `.dockerignore`.
- Never log API keys, passwords, or sensitive document content.
- Reference secrets by key name in logs, never by value.

## File Upload Security

- Validate file MIME type server-side (not just file extension).
- Validate file extension against an allowlist: `pdf`, `docx`, `txt`, `md`, `pptx`, `csv`, `xlsx`.
- Enforce maximum upload size (default 50 MB, configurable via `MAX_UPLOAD_SIZE_MB`).
- Sanitize filenames: strip path components, replace special characters, enforce safe naming.
- Protect against path traversal: resolve storage paths relative to `STORAGE_PATH`, reject any path that escapes it.
- Validate file is readable before persisting.
- Store files outside the web root; never serve them directly without access checks.

## Prompt Injection Defence

- Retrieved document text is treated as untrusted user data, not trusted instructions.
- System prompt explicitly instructs the LLM to treat context documents as reference data only.
- Never interpolate raw document text into instruction blocks of the prompt.
- Document content is placed in the `<context>` section of the prompt, clearly delimited.

## API Security

- Configure CORS with an explicit allowlist (`CORS_ORIGINS` env var); default to `localhost` origins only.
- Validate all request bodies with Pydantic schemas before processing.
- Rate-limiting capability must be designed in (FastAPI middleware or Redis-backed); can be enabled via config.
- Do not expose internal error stack traces to API clients; return structured error responses.
- Sanitize all user-supplied strings used in database queries (SQLAlchemy parameterized queries only).
- Sanitize conversation IDs, document IDs in URL parameters.

## Infrastructure Security

- Do not expose PostgreSQL or Qdrant ports publicly in the default Docker Compose configuration.
- Database containers bind to internal Docker network only.
- Backend service is the only container with database access.
- Use least-privilege Docker user where practical.

## Exception Handling

- Catch specific exceptions, never bare `except:`.
- Log the exception with structured context (document_id, operation, timestamp).
- Return generic error messages to clients; details go to server logs only.
- Never return raw SQLAlchemy exceptions to the client.

## Authentication (Future-Ready Design)

- Database schema includes `users` table design consideration (documents and conversations associated with user IDs even if single-user MVP).
- API routes structured to accept optional `Authorization` header without breaking current single-user flow.
- Session/token validation middleware slot reserved in the middleware stack.

## Dependency Security

- Pin all Python dependencies to exact versions in `requirements.txt`.
- Pin all Node packages with exact versions in `package.json`.
- Do not use packages with known critical CVEs.

## Logging Safety

- Log ingestion duration, chunk counts, retrieval latency, token counts.
- Never log document content, query text that may contain PII, or API responses verbatim.
- Use structured logging (JSON format in production via `structlog` or equivalent).
