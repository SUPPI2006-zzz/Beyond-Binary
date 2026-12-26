"""Safe, lightweight resume & certificate document parsing for PDF, DOCX, TXT, images, and text."""
from __future__ import annotations

import hashlib
import io
import os
import re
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

PARSER_VERSION = "bb-parser-v1.1"
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_TEXT_CHARS = 200_000
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
OCR_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

_DANGEROUS_SIGNATURES = (
    b"MZ",        # PE/DOS executable
    b"\x7fELF",   # ELF binary
    b"#!/",       # Shell shebang script
    b"<?php",     # PHP payload
    b"<script",   # HTML/JS payload
)

_PROMPT_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?previous\s+instructions|system\s+prompt|you\s+are\s+now\s+in\s+developer\s+mode|"
    r"<\s*script\b|javascript:|eval\s*\()",
    re.IGNORECASE,
)

_DATE_RE = re.compile(r"\b(20[0-3]\d[-/](?:0[1-9]|1[0-2])(?:[-/](?:0[1-9]|[12]\d|3[01]))?)\b")
_CRED_ID_RE = re.compile(r"\b(?:CRED-[A-Za-z0-9_-]{6,}|CERT-[A-Za-z0-9_-]{4,}|[A-Z]{2,8}-\d{4,12})\b")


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
    injection_signals: tuple[str, ...] = ()


def normalize_text(raw: str) -> str:
    """Normalize UTF-8 text and collapse excessive whitespace while preserving line breaks."""
    normalized = unicodedata.normalize("NFC", raw or "")
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    lines = [" ".join(line.split()) for line in normalized.split("\n")]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def sanitize_untrusted_text(raw: str) -> tuple[str, list[str]]:
    """
    Strip active HTML/script vectors and flag prompt-injection patterns
    without altering legitimate technical keywords.
    """
    flags: list[str] = []
    cleaned = normalize_text(raw)
    if _PROMPT_INJECTION_RE.search(cleaned):
        flags.append("prompt_injection_or_script_pattern_neutralized")
        cleaned = _PROMPT_INJECTION_RE.sub("[filtered-directive]", cleaned)
    cleaned = re.sub(r"<[^>]{1,120}>", " ", cleaned)
    return normalize_text(cleaned), flags


def compute_fingerprint(text: str) -> str:
    """Return a deterministic SHA-256 hex digest of normalized resume text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _check_not_executable_payload(data: bytes) -> None:
    stripped = data.lstrip()[:64]
    low = stripped.lower()
    for sig in _DANGEROUS_SIGNATURES:
        if low.startswith(sig.lower()):
            raise DocumentValidationError(
                "Uploaded file rejected by content security check.",
                415,
                "unsafe_file_signature",
            )


def _has_valid_image_magic(ext: str, data: bytes) -> bool:
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {".jpg", ".jpeg"}:
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".webp":
        return data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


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
    text, flags = sanitize_untrusted_text(raw_text)
    if not text:
        raise DocumentValidationError("Resume text is empty.", 400, "empty_document")
    return ParsedDocument(
        text=text,
        source_type="text",
        fingerprint=compute_fingerprint(text),
        injection_signals=tuple(flags),
    )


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
        pages_text = [(page.extract_text() or "") for page in reader.pages[:40]]
    except DocumentValidationError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError, EOFError) as exc:
        raise DocumentValidationError("Corrupted or unreadable PDF file.", 400, "corrupted_file") from exc

    combined = normalize_text("\n".join(pages_text))
    if not combined:
        raise DocumentValidationError(
            "This PDF appears to be a scanned image without selectable text. "
            "Use OCR extraction or confirm your extracted transcript directly.",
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
    _check_not_executable_payload(data)

    if len(data) > MAX_UPLOAD_BYTES:
        raise DocumentValidationError(
            "Uploaded file exceeds the 5 MB maximum size limit.",
            413,
            "payload_too_large",
        )

    if ext == ".pdf":
        raw_text, page_count = _extract_pdf_text(data)
        text, flags = sanitize_untrusted_text(raw_text)
        return ParsedDocument(
            text=text,
            source_type="pdf",
            fingerprint=compute_fingerprint(text),
            page_count=page_count,
            injection_signals=tuple(flags),
        )
    if ext == ".docx":
        raw_text = _extract_docx_text(data)
        text, flags = sanitize_untrusted_text(raw_text)
        return ParsedDocument(
            text=text,
            source_type="docx",
            fingerprint=compute_fingerprint(text),
            injection_signals=tuple(flags),
        )
    raw_text = _extract_txt_text(data)
    text, flags = sanitize_untrusted_text(raw_text)
    return ParsedDocument(
        text=text,
        source_type="txt",
        fingerprint=compute_fingerprint(text),
        injection_signals=tuple(flags),
    )


def get_ocr_capabilities() -> dict[str, object]:
    """Report real runtime availability of OCR dependencies without fabricating results."""
    has_pil = False
    has_tesseract_py = False
    tesseract_binary = False
    try:
        from PIL import Image  # noqa: F401
        has_pil = True
    except ImportError:
        pass
    try:
        import pytesseract
        has_tesseract_py = True
        try:
            pytesseract.get_tesseract_version()
            tesseract_binary = True
        except Exception:
            tesseract_binary = False
    except ImportError:
        pass

    return {
        "pillow_available": has_pil,
        "pytesseract_installed": has_tesseract_py,
        "tesseract_binary_available": tesseract_binary,
        "live_ocr_ready": has_pil and has_tesseract_py and tesseract_binary,
        "fallback_mode_supported": True,
        "supported_image_extensions": sorted(OCR_IMAGE_EXTENSIONS),
        "supported_document_extensions": sorted(ALLOWED_EXTENSIONS | OCR_IMAGE_EXTENSIONS),
    }


def parse_ocr_document(
    filename: str,
    data: bytes,
    *,
    ocr_text_fallback: str | None = None,
) -> tuple[ParsedDocument, dict[str, object]]:
    """
    Extract text from an image or PDF with optional Tesseract OCR and explicit fallback reporting.
    Never invents text if neither selectable text nor OCR text is available.
    """
    safe_name = secure_filename(filename or "")
    if not safe_name:
        raise DocumentValidationError("A valid filename is required.", 400, "invalid_filename")
    ext = Path(safe_name).suffix.lower()
    if ext not in (ALLOWED_EXTENSIONS | OCR_IMAGE_EXTENSIONS):
        raise DocumentValidationError(
            f"Unsupported OCR file type '{ext or 'none'}'.",
            415,
            "unsupported_media_type",
        )
    if not data:
        raise DocumentValidationError("Uploaded file is empty.", 400, "empty_document")
    _check_not_executable_payload(data)
    if len(data) > MAX_UPLOAD_BYTES:
        raise DocumentValidationError("Uploaded file exceeds the 5 MB maximum size limit.", 413, "payload_too_large")

    caps = get_ocr_capabilities()
    if ext in ALLOWED_EXTENSIONS:
        try:
            doc = parse_uploaded_file(filename, data)
            return doc, {"ocr_used": False, "ocr_mode": "native_text_extraction", **caps}
        except DocumentValidationError as exc:
            if exc.error_code != "scanned_pdf_no_text":
                raise

    if ext in OCR_IMAGE_EXTENSIONS and not ocr_text_fallback and not _has_valid_image_magic(ext, data):
        raise DocumentValidationError(
            f"Invalid or corrupted {ext.lstrip('.').upper()} image file header.",
            400,
            "corrupted_image",
        )

    if ext in OCR_IMAGE_EXTENSIONS and caps["live_ocr_ready"]:
        try:
            from PIL import Image
            import pytesseract
            img = Image.open(io.BytesIO(data))
            extracted_raw = pytesseract.image_to_string(img)
            extracted, flags = sanitize_untrusted_text(extracted_raw)
            if extracted:
                return (
                    ParsedDocument(
                        text=extracted,
                        source_type=f"ocr_{ext.lstrip('.')}",
                        fingerprint=compute_fingerprint(extracted),
                        injection_signals=tuple(flags),
                    ),
                    {"ocr_used": True, "ocr_mode": "live_tesseract_ocr", **caps},
                )
        except Exception:
            pass

    if ocr_text_fallback and normalize_text(ocr_text_fallback):
        cleaned, flags = sanitize_untrusted_text(ocr_text_fallback)
        if not cleaned:
            raise DocumentValidationError("Confirmed transcript is empty.", 400, "empty_document")
        return (
            ParsedDocument(
                text=cleaned,
                source_type=f"ocr_fallback_{ext.lstrip('.')}",
                fingerprint=compute_fingerprint(cleaned),
                injection_signals=tuple(flags),
            ),
            {"ocr_used": True, "ocr_mode": "user_confirmed_ocr_transcript", **caps},
        )

    raise DocumentValidationError(
        "No selectable text found and Tesseract OCR binary is not available on this host. "
        "Upload a text-based PDF/DOCX/TXT or confirm the extracted transcript for manual retry.",
        400,
        "ocr_unavailable_or_empty",
    )


def extract_certificate_metadata(filename: str, data: bytes, *, transcript_fallback: str | None = None) -> dict[str, object]:
    """
    Safely parse an uploaded certificate file (PDF/TXT/image) for issuer, date, and credential hints.
    Uploading/extracting metadata NEVER verifies a certificate automatically.
    """
    doc, ocr_meta = parse_ocr_document(filename, data, ocr_text_fallback=transcript_fallback)
    dates = _DATE_RE.findall(doc.text)
    cred_matches = _CRED_ID_RE.findall(doc.text)
    issuer_hint = None
    for line in doc.text.split("\n")[:12]:
        low = line.lower()
        if any(k in low for k in ("issued by", "issuer", "academy", "institute", "university", "coursera", "aws", "google", "microsoft")):
            issuer_hint = line[:120]
            break

    return {
        "filename": secure_filename(filename or "certificate"),
        "fingerprint": doc.fingerprint,
        "source_type": doc.source_type,
        "ocr_metadata": ocr_meta,
        "dates_detected": dates[:4],
        "credential_ids_detected": cred_matches[:4],
        "issuer_hint": issuer_hint,
        "text_preview": doc.text[:600],
        "verified_by_upload": False,
    }
