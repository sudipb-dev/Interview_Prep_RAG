"""SHA-256 checksum calculator for uploaded files."""
from __future__ import annotations

import hashlib
from io import BytesIO


def calculate_sha256(content: bytes) -> str:
    """
    Calculate SHA-256 hash of file content.

    Processes content in 64 KB chunks to be memory-safe
    for large files even when content is passed as bytes.

    Args:
        content: Raw file bytes.

    Returns:
        Lowercase hex-encoded SHA-256 digest string (64 characters).
    """
    sha256 = hashlib.sha256()
    chunk_size = 64 * 1024  # 64 KB

    buf = BytesIO(content)
    while True:
        chunk = buf.read(chunk_size)
        if not chunk:
            break
        sha256.update(chunk)

    return sha256.hexdigest()


def calculate_sha256_from_path(file_path: str) -> str:
    """
    Calculate SHA-256 hash of a file on disk.

    Streams the file in 64 KB chunks to avoid loading it entirely in memory.

    Args:
        file_path: Absolute path to the file.

    Returns:
        Lowercase hex-encoded SHA-256 digest string (64 characters).
    """
    sha256 = hashlib.sha256()
    chunk_size = 64 * 1024

    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            sha256.update(chunk)

    return sha256.hexdigest()
