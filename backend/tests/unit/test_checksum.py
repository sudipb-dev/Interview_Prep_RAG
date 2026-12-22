"""Unit tests for SHA-256 checksum calculator."""
import pytest
from app.services.document.checksum_calculator import calculate_sha256


class TestCalculateSha256:
    def test_known_hash(self):
        # SHA-256 of empty string
        result = calculate_sha256(b"")
        assert result == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_deterministic(self):
        content = b"Hello, World!"
        assert calculate_sha256(content) == calculate_sha256(content)

    def test_different_content_different_hash(self):
        h1 = calculate_sha256(b"content A")
        h2 = calculate_sha256(b"content B")
        assert h1 != h2

    def test_returns_64_char_hex_string(self):
        result = calculate_sha256(b"test")
        assert len(result) == 64
        assert all(c in "0123456789abcdef" for c in result)

    def test_large_content(self):
        # 10 MB of data — should not raise MemoryError
        large = b"x" * (10 * 1024 * 1024)
        result = calculate_sha256(large)
        assert len(result) == 64
