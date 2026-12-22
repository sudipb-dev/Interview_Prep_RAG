"""Unit tests for FileValidator and related utilities."""
import pytest
from app.services.document.file_validator import (
    FileValidator,
    sanitize_filename,
    validate_extension,
    validate_readable,
    validate_size,
)
from app.core.exceptions import FileTooLargeError, InvalidFileTypeError, ValidationError


MAX_SIZE = 10 * 1024 * 1024  # 10 MB for tests


class TestValidateExtension:
    def test_valid_pdf(self):
        assert validate_extension("document.pdf") == "pdf"

    def test_valid_docx(self):
        assert validate_extension("notes.docx") == "docx"

    def test_valid_txt(self):
        assert validate_extension("readme.txt") == "txt"

    def test_valid_md(self):
        assert validate_extension("notes.md") == "md"

    def test_uppercase_extension_normalized(self):
        assert validate_extension("FILE.PDF") == "pdf"

    def test_invalid_extension_raises(self):
        with pytest.raises(InvalidFileTypeError):
            validate_extension("script.exe")

    def test_no_extension_raises(self):
        with pytest.raises(InvalidFileTypeError):
            validate_extension("nodotfile")

    def test_zip_extension_raises(self):
        with pytest.raises(InvalidFileTypeError):
            validate_extension("archive.zip")


class TestValidateSize:
    def test_exactly_at_limit(self):
        validate_size(MAX_SIZE, MAX_SIZE)  # should not raise

    def test_just_over_limit_raises(self):
        with pytest.raises(FileTooLargeError):
            validate_size(MAX_SIZE + 1, MAX_SIZE)

    def test_zero_bytes_allowed(self):
        # validate_size doesn't reject zero — validate_readable does
        validate_size(0, MAX_SIZE)

    def test_error_message_contains_size(self):
        with pytest.raises(FileTooLargeError, match="MB"):
            validate_size(MAX_SIZE + 1, MAX_SIZE)


class TestValidateReadable:
    def test_non_empty_content_passes(self):
        validate_readable(b"hello")  # should not raise

    def test_empty_content_raises(self):
        with pytest.raises(ValidationError):
            validate_readable(b"")

    def test_too_small_raises(self):
        with pytest.raises(ValidationError):
            validate_readable(b"ab")  # < 4 bytes


class TestSanitizeFilename:
    def test_safe_name_unchanged(self):
        assert sanitize_filename("document.pdf") == "document.pdf"

    def test_path_separators_stripped(self):
        result = sanitize_filename("../../etc/passwd.pdf")
        assert "/" not in result
        assert "\\" not in result

    def test_unsafe_chars_replaced(self):
        result = sanitize_filename("my file!@#.pdf")
        assert "!" not in result
        assert "@" not in result
        assert " " not in result

    def test_extension_preserved(self):
        result = sanitize_filename("My Document.docx")
        assert result.endswith(".docx")

    def test_empty_stem_fallback(self):
        result = sanitize_filename(".pdf")
        assert len(result) > 0

    def test_long_name_truncated(self):
        long_name = "a" * 300 + ".pdf"
        result = sanitize_filename(long_name)
        assert len(result) <= 255


class TestFileValidator:
    def test_valid_pdf_accepted(self):
        validator = FileValidator(max_size_bytes=MAX_SIZE)
        content = b"%PDF-1.4 some content here"
        ext = validator.validate("test.pdf", content)
        assert ext == "pdf"

    def test_too_large_raises(self):
        validator = FileValidator(max_size_bytes=100)
        with pytest.raises(FileTooLargeError):
            validator.validate("test.txt", b"x" * 101)

    def test_invalid_extension_raises(self):
        validator = FileValidator(max_size_bytes=MAX_SIZE)
        with pytest.raises(InvalidFileTypeError):
            validator.validate("malware.exe", b"content")
