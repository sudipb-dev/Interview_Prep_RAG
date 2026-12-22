"""Citation schema (shared between chat and conversation schemas)."""
from __future__ import annotations

from pydantic import BaseModel


class CitationSchema(BaseModel):
    document_name: str
    page_number: int | None = None
    section_name: str | None = None
    excerpt: str
    relevance_score: float
