"""File validation service for uploaded documents."""
from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from app.core.exceptions import FileTooLargeError, InvalidFileTypeError, ValidationError

# Allowed file extensions (lowercase)
ALLOWED_EXTENSIONS: frozenset[str] = frozenset({
    "pdf", "docx", "txt", "md", "pptx", "csv", "xlsx"
})

# Allowed MIME type prefixes / exact types
# Note: python-magic may identify markdown/text files as various text/* types
# (e.g. text/x-java for files containing Java code, text/x-python, etc.)
# We allow all text/* and common application/* types for supported extensions.
ALLOWED_MIME_TYPES: frozenset[str] = frozenset({
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "text/plain",
    "text/markdown",
    "text/csv",
    "text/x-markdown",
    "text/x-java",          # markdown files containing Java code
    "text/x-python",        # markdown files containing Python code
    "text/x-script.python",
    "text/html",            # some markdown renderers
    "text/rtf",
    "application/octet-stream",  # generic fallback for unknown types
    "application/zip",  # OOXML formats can appear as zip
})

# Unsafe filename characters (anything not alphanumeric, dash, underscore, dot)
_UNSAFE_CHARS = re.compile(r"[^\w.\-]")
_MAX_FILENAME_LENGTH = 255


def validate_extension(filename: str) -> str:
    """
    Validate and return the file extension (lowercase, no dot).
    Raises InvalidFileTypeError if not in allowlist.
    """
    path = Path(filename)
    if not path.suffix:
        raise InvalidFileTypeError(
            f"File '{filename}' has no extension. Supported types: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    ext = path.suffix.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise InvalidFileTypeError(
            f"File type '.{ext}' is not supported. Supported types: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    return ext


def validate_mime_type(content: bytes, filename: str) -> str:
    """
    Validate MIME type using python-magic.
    Falls back to extension-based detection if magic is unavailable.
    Returns the detected MIME type string.
    Raises InvalidFileTypeError if not in allowlist.
    """
    mime_type = _detect_mime_type(content, filename)
    # Accept if any allowed MIME type matches as prefix or exact
    # Accept any text/* MIME type (covers text/x-java, text/x-python, etc.)
    # Also accept specifically allowed application/* types
    if mime_type.startswith("text/") or any(
        mime_type == allowed
        for allowed in ALLOWED_MIME_TYPES
        if allowed.startswith("application/")
    ):
        return mime_type
    if not any(
        mime_type.startswith(allowed) or mime_type == allowed
        for allowed in ALLOWED_MIME_TYPES
    ):
        raise InvalidFileTypeError(
            f"File MIME type '{mime_type}' is not permitted. Upload a supported document type."
        )
    return mime_type


def _detect_mime_type(content: bytes, filename: str) -> str:
    """Detect MIME type, falling back to extension-based mapping."""
    try:
        import magic  # type: ignore
        return magic.from_buffer(content[:4096], mime=True)
    except ImportError:
        # Fallback: use extension-based mapping
        ext = Path(filename).suffix.lstrip(".").lower()
        return _EXT_TO_MIME.get(ext, "application/octet-stream")


_EXT_TO_MIME: dict[str, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "txt": "text/plain",
    "md": "text/markdown",
    "csv": "text/csv",
}


def validate_size(size_bytes: int, max_size_bytes: int) -> None:
    """
    Validate file size is within limit.
    Raises FileTooLargeError if size exceeds max_size_bytes.
    """
    if size_bytes > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        actual_mb = size_bytes / (1024 * 1024)
        raise FileTooLargeError(
            f"File size {actual_mb:.1f} MB exceeds the maximum allowed size of {max_mb:.0f} MB."
        )


def validate_readable(content: bytes) -> None:
    """
    Check the file is not empty and appears readable.
    Raises ValidationError for empty files.
    """
    if not content:
        raise ValidationError("Uploaded file is empty.")
    if len(content) < 4:
        raise ValidationError("Uploaded file is too small to be a valid document.")


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename:
    - Strip path separators and directory components
    - Replace unsafe characters with underscores
    - Truncate to MAX_FILENAME_LENGTH
    - Preserve the extension
    """
    # Strip path components
    basename = Path(filename).name
    if not basename:
        basename = "document"

    # Split name and extension
    stem = Path(basename).stem
    suffix = Path(basename).suffix

    # Replace unsafe characters
    clean_stem = _UNSAFE_CHARS.sub("_", stem)
    clean_suffix = _UNSAFE_CHARS.sub("_", suffix)

    # Ensure not empty after cleaning
    if not clean_stem:
        clean_stem = "document"

    # Reconstruct and truncate
    result = clean_stem + clean_suffix
    if len(result) > _MAX_FILENAME_LENGTH:
        max_stem_len = _MAX_FILENAME_LENGTH - len(clean_suffix)
        result = clean_stem[:max_stem_len] + clean_suffix

    return result


class FileValidator:
    """
    Validates uploaded files against configured rules.

    Usage:
        validator = FileValidator(settings)
        ext = validator.validate(filename, content)
    """

    def __init__(self, max_size_bytes: int, allowed_extensions: list[str] | None = None) -> None:
        self.max_size_bytes = max_size_bytes
        if allowed_extensions:
            self.allowed_extensions = frozenset(e.lower() for e in allowed_extensions)
        else:
            self.allowed_extensions = ALLOWED_EXTENSIONS

    def validate(self, filename: str, content: bytes) -> str:
        """
        Run all validations on a file.

        Returns the detected file extension.
        Raises InvalidFileTypeError, FileTooLargeError, or ValidationError on failure.
        """
        validate_readable(content)
        validate_size(len(content), self.max_size_bytes)
        ext = validate_extension(filename)
        if ext not in self.allowed_extensions:
            raise InvalidFileTypeError(
                f"File type '.{ext}' is not in the configured allowlist."
            )
        validate_mime_type(content, filename)
        return ext
