"""Read text from uploaded documents with Tesseract."""

import io
from dataclasses import dataclass

import pytesseract
from PIL import Image

# Tesseract language data installed in the Docker image
LANGUAGES = "eng+deu"


@dataclass
class OcrResult:
    text: str
    confidence: float  # average word confidence, from 0 to 100


def read_image(data: bytes) -> OcrResult:
    """Run OCR on one image (PNG or JPG) and return the text and a confidence value."""
    image = Image.open(io.BytesIO(data))
    text = pytesseract.image_to_string(image, lang=LANGUAGES)
    details = pytesseract.image_to_data(
        image, lang=LANGUAGES, output_type=pytesseract.Output.DICT
    )
    scores = [float(c) for c in details["conf"] if float(c) >= 0]
    confidence = sum(scores) / len(scores) if scores else 0.0
    return OcrResult(text=text.strip(), confidence=confidence)