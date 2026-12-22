"""Text cleaning utilities for extracted document content."""
from __future__ import annotations

import re
import unicodedata


# Patterns that match common header/footer boilerplate
_BOILERPLATE_PATTERNS: list[re.Pattern] = [
    re.compile(r"^\s*Page\s+\d+\s+of\s+\d+\s*$", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^\s*\d+\s*$", re.MULTILINE),  # Lone page numbers
    re.compile(r"(?:Confidential|CONFIDENTIAL|DRAFT|draft)\s*$", re.MULTILINE),
    re.compile(r"^\s*[-=_]{3,}\s*$", re.MULTILINE),  # Horizontal rules
]

# Heading markers to preserve
_HEADING_PATTERN = re.compile(r"^(#{1,6}\s.+)$", re.MULTILINE)


def normalize_whitespace(text: str) -> str:
    """
    Normalize whitespace:
    - Collapse multiple spaces to single
    - Collapse 3+ consecutive newlines to 2
    - Strip trailing whitespace from lines
    """
    # Normalize unicode
    text = unicodedata.normalize("NFKC", text)

    # Replace null bytes and replacement characters
    text = text.replace("\x00", " ").replace("\ufffd", " ")

    # Strip trailing spaces on each line
    text = "\n".join(line.rstrip() for line in text.splitlines())

    # Collapse multiple spaces to single (not at line start for indentation)
    text = re.sub(r"[ \t]{2,}", " ", text)

    # Collapse 3+ newlines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def remove_boilerplate(text: str) -> str:
    """Remove common header/footer patterns."""
    for pattern in _BOILERPLATE_PATTERNS:
        text = pattern.sub("", text)
    return text


def fix_encoding_issues(text: str) -> str:
    """Fix common encoding artifacts."""
    replacements = {
        "\u2019": "'",   # Right single quote
        "\u2018": "'",   # Left single quote
        "\u201c": '"',   # Left double quote
        "\u201d": '"',   # Right double quote
        "\u2013": "-",   # En dash
        "\u2014": "--",  # Em dash
        "\u2026": "...", # Ellipsis
        "\u00a0": " ",   # Non-breaking space
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    return text


def clean_text(text: str) -> str:
    """
    Apply all cleaning steps to extracted document text.

    Steps:
    1. Fix encoding issues
    2. Remove boilerplate patterns
    3. Normalize whitespace

    Returns cleaned text, or empty string if content is empty after cleaning.
    """
    if not text:
        return ""

    text = fix_encoding_issues(text)
    text = remove_boilerplate(text)
    text = normalize_whitespace(text)

    return text


class TextCleaner:
    """
    Stateful text cleaner with configurable boilerplate patterns.

    Usage:
        cleaner = TextCleaner()
        cleaned = cleaner.clean(raw_text)
    """

    def __init__(
        self,
        extra_patterns: list[str] | None = None,
    ) -> None:
        self._extra_patterns: list[re.Pattern] = []
        if extra_patterns:
            for pattern in extra_patterns:
                self._extra_patterns.append(re.compile(pattern, re.MULTILINE))

    def clean(self, text: str) -> str:
        """Clean extracted text."""
        text = clean_text(text)
        for pattern in self._extra_patterns:
            text = pattern.sub("", text)
        return text
