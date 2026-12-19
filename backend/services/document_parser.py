"""Safe, lightweight resume document parsing for PDF, DOCX, TXT, and direct text."""
from __future__ import annotations

import hashlib
import io
import os
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from werkzeug.utils import secure_filename

PARSER_VERSION = "bb-parser-v1.0"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 200_000
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


class DocumentValidationError(Exception):
    """Raised when an uploaded document or text input fails validation."""

    def __init__(self, message: str, status_code: int = 400, error_code: str = "invalid_document"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


@dataclass(frozen=True)
class ParsedDocument:
    text: str
    source_type: str
    fingerprint: str
    parser_version: str = PARSER_VERSION
    page_count: int | None = None


def normalize_text(raw: str) -> str:
    """Normalize UTF-8 text and collapse excessive whitespace while preserving line breaks."""
    normalized = unicodedata.normalize("NFC", raw or "")
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    lines = [" ".join(line.split()) for line in normalized.split("\n")]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def compute_fingerprint(text: str) -> str:
    """Return a deterministic SHA-256 hex digest of normalized resume text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_direct_text(raw_text: str) -> ParsedDocument:
    """Validate and normalize direct pasted resume text."""
    if not isinstance(raw_text, str):
        raise DocumentValidationError("Resume text must be a UTF-8 string.", 400, "invalid_text")
    if len(raw_text) > MAX_TEXT_CHARS:
        raise DocumentValidationError(
            f"Resume text exceeds maximum length of {MAX_TEXT_CHARS} characters.",
            413,
            "text_too_large",
        )
    text = normalize_text(raw_text)
    if not text:
        raise DocumentValidationError("Resume text is empty.", 400, "empty_document")
    return ParsedDocument(text=text, source_type="text", fingerprint=compute_fingerprint(text))


def _extract_pdf_text(data: bytes) -> tuple[str, int]:
    if not data.lstrip().startswith(b"%PDF"):
        raise DocumentValidationError("Corrupted or invalid PDF file.", 400, "corrupted_file")
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            try:
                decrypt_result = reader.decrypt("")
            except Exception as exc:
                raise DocumentValidationError("Encrypted PDF files are not supported.", 400, "encrypted_pdf") from exc
            if not decrypt_result:
                raise DocumentValidationError("Encrypted PDF files are not supported.", 400, "encrypted_pdf")
        page_count = len(reader.pages)
        if page_count == 0:
            raise DocumentValidationError("PDF contains no pages.", 400, "empty_document")
        pages_text = [(page.extract_text() or "") for page in reader.pages]
    except DocumentValidationError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError, EOFError) as exc:
        raise DocumentValidationError("Corrupted or unreadable PDF file.", 400, "corrupted_file") from exc

    combined = normalize_text("\n".join(pages_text))
    if not combined:
        raise DocumentValidationError(
            "This PDF appears to be a scanned image without selectable text. "
            "Please upload a text-based PDF, DOCX, TXT, or paste your resume text directly.",
            400,
            "scanned_pdf_no_text",
        )
    return combined, page_count


def _extract_docx_text(data: bytes) -> str:
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
            tmp.write(data)
            tmp_path = tmp.name
        doc = Document(tmp_path)
        parts: list[str] = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
                if row_cells:
                    parts.append(" | ".join(row_cells))
    except (BadZipFile, PackageNotFoundError, KeyError, ValueError, TypeError, OSError) as exc:
        raise DocumentValidationError("Corrupted or invalid DOCX file.", 400, "corrupted_file") from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    combined = normalize_text("\n".join(parts))
    if not combined:
        raise DocumentValidationError("DOCX document is empty.", 400, "empty_document")
    return combined


def _extract_txt_text(data: bytes) -> str:
    if b"\x00" in data[:4096]:
        raise DocumentValidationError("Corrupted or binary TXT file.", 400, "corrupted_file")
    decoded: str | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            decoded = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if decoded is None:
        raise DocumentValidationError("Unable to decode TXT file as text.", 400, "corrupted_file")
    combined = normalize_text(decoded)
    if not combined:
        raise DocumentValidationError("TXT document is empty.", 400, "empty_document")
    return combined


def parse_uploaded_file(filename: str, data: bytes) -> ParsedDocument:
    """Validate and extract text from an uploaded PDF, DOCX, or TXT file."""
    safe_name = secure_filename(filename or "")
    if not safe_name:
        raise DocumentValidationError("A valid filename is required.", 400, "invalid_filename")

    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file type '{ext or 'none'}'. Allowed types: PDF, DOCX, TXT.",
            415,
            "unsupported_media_type",
        )

    if not data:
        raise DocumentValidationError("Uploaded file is empty.", 400, "empty_document")

    if len(data) > MAX_UPLOAD_BYTES:
        raise DocumentValidationError(
            "Uploaded file exceeds the 5 MB maximum size limit.",
            413,
            "payload_too_large",
        )

    if ext == ".pdf":
        text, page_count = _extract_pdf_text(data)
        return ParsedDocument(text=text, source_type="pdf", fingerprint=compute_fingerprint(text), page_count=page_count)
    if ext == ".docx":
        text = _extract_docx_text(data)
        return ParsedDocument(text=text, source_type="docx", fingerprint=compute_fingerprint(text))
    text = _extract_txt_text(data)
    return ParsedDocument(text=text, source_type="txt", fingerprint=compute_fingerprint(text))
