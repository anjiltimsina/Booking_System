from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError


class ExtractionError(Exception):
    """Raised when no usable text can be read from an uploaded file."""


def extract_text(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        text = _extract_pdf(content)
    elif extension == ".txt":
        text = _extract_txt(content)
    else:
        raise ExtractionError("Only .pdf and .txt files are supported")

    # PDF lines often break in the middle of a sentence
    text = " ".join(text.split())
    if not text:
        raise ExtractionError("No text found. Scanned PDFs are not supported")
    return text


def _extract_pdf(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() for page in reader.pages)
    except (DependencyError, PyPdfError) as error:
        raise ExtractionError("The PDF is damaged or password protected") from error


def _extract_txt(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ExtractionError("The text file must be UTF-8 encoded") from error
