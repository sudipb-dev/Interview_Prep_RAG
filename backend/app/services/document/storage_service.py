"""Persistent file storage service."""
from __future__ import annotations

import aiofiles
import uuid
from pathlib import Path

from app.core.exceptions import ValidationError


class StorageService:
    """
    Stores uploaded files in a structured directory layout.

    Layout:
        {storage_root}/{document_id}/{sanitized_filename}

    Path traversal protection:
        All stored paths are resolved and validated to be descendants
        of the storage_root.
    """

    def __init__(self, storage_root: str | Path) -> None:
        self.storage_root = Path(storage_root).resolve()

    async def store(
        self,
        content: bytes,
        filename: str,
        document_id: str | uuid.UUID | None = None,
    ) -> Path:
        """
        Persist file content to storage.

        Args:
            content: Raw file bytes.
            filename: Sanitized filename (must already be sanitized).
            document_id: Directory partition. If None, a new UUID is generated.

        Returns:
            Absolute path to the stored file.

        Raises:
            ValidationError: If resolved path escapes the storage root.
        """
        doc_id = str(document_id) if document_id else str(uuid.uuid4())
        dest_dir = self.storage_root / doc_id
        dest_path = dest_dir / filename

        # Path traversal guard
        resolved = dest_path.resolve()
        if not str(resolved).startswith(str(self.storage_root)):
            raise ValidationError(
                f"Resolved storage path '{resolved}' escapes the storage root. "
                "Potential path traversal attempt."
            )

        dest_dir.mkdir(parents=True, exist_ok=True)

        async with aiofiles.open(resolved, "wb") as f:
            await f.write(content)

        return resolved

    async def delete(self, storage_path: str | Path) -> bool:
        """
        Delete a stored file.

        Returns True if deleted, False if file not found.
        Does NOT delete the parent directory.
        """
        path = Path(storage_path).resolve()

        # Safety check — only delete within storage root
        if not str(path).startswith(str(self.storage_root)):
            raise ValidationError(
                f"Path '{path}' is outside the storage root. Deletion refused."
            )

        if path.exists():
            path.unlink()
            return True
        return False

    def get_path(self, document_id: str, filename: str) -> Path:
        """
        Return the expected storage path for a document without creating it.
        """
        return self.storage_root / str(document_id) / filename
