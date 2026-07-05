"""
CareerIQ v2 — PDF Parser Utility
Extracts clean text from PDF CVs. Falls back to raw byte decode for scanned PDFs.
"""

from pathlib import Path


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Extracts text from PDF bytes using pdfplumber.
    Falls back gracefully if pdfplumber is unavailable.
    Returns clean, newline-separated text.
    """
    try:
        import pdfplumber
        import io

        text_parts = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text.strip())

        full_text = "\n\n".join(text_parts)
        if len(full_text.strip()) < 50:
            return _fallback_extract(file_bytes)
        return full_text

    except ImportError:
        return _fallback_extract(file_bytes)
    except Exception as e:
        return f"[PDF extraction error: {e}] Please paste your CV text manually."


def _fallback_extract(file_bytes: bytes) -> str:
    """Last-resort: strip non-printable bytes and return whatever text survives."""
    try:
        text = file_bytes.decode("utf-8", errors="ignore")
        # Strip common PDF binary noise
        lines = [
            line.strip()
            for line in text.splitlines()
            if len(line.strip()) > 10 and not line.startswith(("%", "<<", ">>", "stream"))
        ]
        return "\n".join(lines)
    except Exception:
        return "[Could not parse PDF. Please paste your CV text manually.]"


def extract_text_from_upload(uploaded_file) -> str:
    """
    Handles a Streamlit UploadedFile object.
    Detects PDF vs plain text automatically.
    """
    name = uploaded_file.name.lower()
    raw = uploaded_file.read()

    if name.endswith(".pdf"):
        return extract_text_from_pdf(raw)
    else:
        # txt, md, docx-as-text
        return raw.decode("utf-8", errors="ignore")
