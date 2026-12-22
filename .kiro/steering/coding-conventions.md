# Coding Conventions

## Python (Backend)

### Style
- PEP 8, enforced via `ruff` linter.
- Maximum line length: 100 characters.
- Use double quotes for strings.
- `black`-compatible formatting.

### Naming
- Modules and packages: `snake_case`
- Classes: `PascalCase`
- Functions and variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Private members: `_leading_underscore`
- Abstract base classes: prefix with `Base` (e.g., `BaseEmbeddingProvider`)

### Type Hints
- All public function signatures must have complete type hints (parameters + return types).
- Use `from __future__ import annotations` for forward references.
- Use `Optional[X]` or `X | None` (Python 3.10+ union syntax preferred).
- Collections: `list[str]`, `dict[str, Any]`, not `List`, `Dict`.

### Pydantic Models
- All request/response schemas are `pydantic.BaseModel` subclasses.
- Use `model_config = ConfigDict(...)` (Pydantic v2 style).
- Validators use `@field_validator` and `@model_validator`.
- Never use `dict()` on models; use `model_dump()`.

### SQLAlchemy Models
- Declarative base from `sqlalchemy.orm`.
- Table names: `snake_case` plural (e.g., `documents`, `document_chunks`).
- Primary keys: `UUID` type stored as `String(36)` or native `UUID` column.
- Use `Mapped[T]` annotations (SQLAlchemy 2.x style).
- All models in `app/models/`.

### FastAPI Conventions
- Route handlers are thin: validate input, call service, return response schema.
- Business logic lives in service classes, not in route handlers.
- Use `Depends()` for dependency injection of services and DB sessions.
- Use `APIRouter` with prefix and tags per domain.
- Return Pydantic response models from all endpoints.

### Async
- Prefer `async def` for I/O-bound functions.
- Use `asyncio.run_in_executor` for CPU-bound blocking calls.
- Never call blocking I/O inside `async def` without an executor.

### Docstrings
- All public classes, methods, and functions must have docstrings.
- Use Google-style docstrings:
  ```python
  def process_document(doc_id: str) -> ProcessingResult:
      """Process a document through the ingestion pipeline.

      Args:
          doc_id: The unique identifier of the document to process.

      Returns:
          ProcessingResult containing chunk count and status.

      Raises:
          DocumentNotFoundError: If the document does not exist.
      """
  ```

### Error Handling
- Define custom exception classes in `app/core/exceptions.py`.
- Use specific exception types, not bare `Exception`.
- FastAPI exception handlers in `app/core/error_handlers.py`.
- Never swallow exceptions silently; log and re-raise or convert.

### Imports
- Standard library → third-party → local application (separated by blank lines).
- Avoid wildcard imports (`from module import *`).
- Absolute imports only inside the `app/` package.

## TypeScript (Frontend)

### Style
- ESLint + Prettier enforced.
- Semicolons required.
- Double quotes for JSX attributes, single quotes for TS strings.

### Naming
- Components: `PascalCase` files and function names.
- Hooks: `useCamelCase`.
- Services/utilities: `camelCase`.
- Types/interfaces: `PascalCase`.
- Constants: `UPPER_SNAKE_CASE`.

### Component Structure
- Functional components only (no class components).
- Props interfaces defined above the component.
- Hooks called at the top of the component body.
- Extract complex logic into custom hooks in `src/hooks/`.

### React Query
- All server state via `useQuery` / `useMutation`; no manual `useState` for server data.
- Query keys as typed constants in `src/services/queryKeys.ts`.
- Error and loading states handled at the component level.

### API Services
- All API calls in `src/services/` as typed functions.
- Use `axios` or `fetch` with typed responses.
- Never call `fetch` directly in components.

### File Organization
```
src/
├── components/      # Reusable UI components
├── pages/           # Route-level page components
├── hooks/           # Custom React hooks
├── services/        # API call functions + query keys
├── types/           # TypeScript type definitions
└── layouts/         # Page layout wrappers
```

## General Rules (Both Languages)

- **No magic numbers**: named constants only.
- **No commented-out code** in committed files.
- **No TODO comments** for mandatory functionality; either implement it or file a task.
- **No duplicated business logic**: extract shared logic into a shared utility.
- **Fail loudly in development, gracefully in production**: raise in dev, return structured error in prod.
