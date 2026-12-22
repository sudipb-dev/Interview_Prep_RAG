"""Unit tests for TextCleaner."""
import pytest
from app.services.document.text_cleaner import TextCleaner, clean_text, normalize_whitespace


class TestNormalizeWhitespace:
    def test_collapses_multiple_spaces(self):
        result = normalize_whitespace("hello  world")
        assert result == "hello world"

    def test_collapses_multiple_newlines(self):
        result = normalize_whitespace("line1\n\n\n\nline2")
        assert result == "line1\n\nline2"

    def test_strips_trailing_spaces(self):
        result = normalize_whitespace("line   \nother")
        assert "   " not in result

    def test_null_bytes_removed(self):
        result = normalize_whitespace("hel\x00lo")
        assert "\x00" not in result


class TestCleanText:
    def test_empty_string_returns_empty(self):
        assert clean_text("") == ""

    def test_normal_text_preserved(self):
        text = "HashMap is a data structure."
        result = clean_text(text)
        assert "HashMap" in result
        assert "data structure" in result

    def test_smart_quotes_normalized(self):
        result = clean_text("\u201cquoted\u201d")
        assert '"' in result

    def test_en_dash_normalized(self):
        result = clean_text("2024\u20132025")
        assert "-" in result

    def test_boilerplate_removed(self):
        text = "Some content\nPage 1 of 10\nMore content"
        result = clean_text(text)
        assert "Page 1 of 10" not in result


class TestTextCleaner:
    def test_clean_delegates_to_clean_text(self):
        cleaner = TextCleaner()
        assert cleaner.clean("hello world") == "hello world"

    def test_extra_patterns_applied(self):
        cleaner = TextCleaner(extra_patterns=[r"REMOVE_THIS"])
        result = cleaner.clean("keep REMOVE_THIS this")
        assert "REMOVE_THIS" not in result
