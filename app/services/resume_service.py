"""Resume text extraction for PDF, DOCX, and TXT files."""

from io import BytesIO

from docx import Document
from pypdf import PdfReader


def extract_resume(file_bytes: bytes, filename: str) -> str:
    """Extract readable text from a supported resume file."""
    name = (filename or "").lower()

    if name.endswith(".pdf"):
        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if name.endswith(".docx"):
        document = Document(BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)

    if name.endswith(".txt"):
        return file_bytes.decode("utf-8", errors="ignore")

    raise ValueError("Please upload a PDF, DOCX, or TXT resume.")
