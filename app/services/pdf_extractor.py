import re
from dataclasses import dataclass
from pathlib import Path
from pypdf import PdfReader


class PDFExtractionError(Exception):
    """Raised when a PDF is invalid, encrypted, out of range, or contains no text."""
    pass


@dataclass
class ExtractedDocument:
    filename: str
    total_pages: int
    start_page: int
    end_page: int
    text: str
    character_count: int


def _clean_extracted_text(raw_text: str) -> str:
    """Fix line-break hyphenation and normalize whitespace for natural TTS pacing."""
    # Rejoin words split across lines with a hyphen (e.g., "infor-\nmation" -> "information")
    text = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", raw_text)
    # Replace single newlines inside paragraphs with spaces
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    # Collapse 3+ consecutive newlines into a clean paragraph break
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse multiple spaces/tabs
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def extract_text_from_pdf(
    pdf_path: Path,
    start_page: int = 1,
    end_page: int | None = None,
) -> ExtractedDocument:
    """
    Extract and clean text from a 1-indexed inclusive page range.
    """
    if not pdf_path.exists() or pdf_path.suffix.lower() != ".pdf":
        raise PDFExtractionError("Invalid PDF file path.")

    try:
        reader = PdfReader(str(pdf_path))
    except Exception as exc:
        raise PDFExtractionError(f"Could not read PDF file: {exc}") from exc

    if reader.is_encrypted:
        raise PDFExtractionError("Encrypted/password-protected PDFs are not supported.")

    total_pages = len(reader.pages)
    if total_pages == 0:
        raise PDFExtractionError("The uploaded PDF contains zero pages.")

    resolved_end = end_page if end_page is not None else total_pages

    if start_page < 1 or resolved_end > total_pages or start_page > resolved_end:
        raise PDFExtractionError(
            f"Invalid page range ({start_page}-{resolved_end}). "
            f"Document has {total_pages} page(s)."
        )

    extracted_pages: list[str] = []
    for page_num in range(start_page - 1, resolved_end):
        page_text = reader.pages[page_num].extract_text() or ""
        if page_text.strip():
            extracted_pages.append(page_text)

    cleaned_text = _clean_extracted_text("\n\n".join(extracted_pages))

    if not cleaned_text:
        raise PDFExtractionError(
            "No selectable text found in the selected pages. "
            "This PDF may be a scanned image."
        )

    return ExtractedDocument(
        filename=pdf_path.name,
        total_pages=total_pages,
        start_page=start_page,
        end_page=resolved_end,
        text=cleaned_text,
        character_count=len(cleaned_text),
    )