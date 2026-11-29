"""Read text from uploaded documents with Tesseract."""

import io
from dataclasses import dataclass

import pypdfium2
import pytesseract
from PIL import Image

# Tesseract language data installed in the Docker image
LANGUAGES = "eng+deu"


@dataclass
class OcrResult:
    text: str
    confidence: float  # average word confidence, from 0 to 100



def _read(image: Image.Image) -> OcrResult:
    """Run OCR on one picture and return the text and a confidence value."""
    text = pytesseract.image_to_string(image, lang=LANGUAGES)
    details = pytesseract.image_to_data(
        image, lang=LANGUAGES, output_type=pytesseract.Output.DICT
    )
    scores = [float(c) for c in details["conf"] if float(c) >= 0]
    confidence = sum(scores) / len(scores) if scores else 0.0
    return OcrResult(text=text.strip(), confidence=confidence)


def read_image(data: bytes) -> OcrResult:
    """OCR for a PNG or JPG file."""
    return _read(Image.open(io.BytesIO(data)))


def read_pdf(data: bytes) -> OcrResult:
    """OCR for a PDF: every page is drawn as a picture and read one by one."""
    pdf = pypdfium2.PdfDocument(data)
    results = [_read(page.render(scale=2).to_pil()) for page in pdf]
    if not results:
        return OcrResult(text="", confidence=0.0)
    text = "\n\n".join(result.text for result in results)
    confidence = sum(result.confidence for result in results) / len(results)
    return OcrResult(text=text, confidence=confidence)


def read_document(data: bytes, filename: str) -> OcrResult:
    """Pick the right reader from the file name."""
    if filename.lower().endswith(".pdf"):
        return read_pdf(data)
    return read_image(data)