import io
import shutil

import pytest
from PIL import Image, ImageDraw, ImageFont

pytest.importorskip("pytesseract")
pytest.importorskip("pypdfium2")

from ocr import read_document, read_image

needs_tesseract = pytest.mark.skipif(
    shutil.which("tesseract") is None, reason="Tesseract is not installed"
)


def make_sample_image(text: str, file_format: str = "PNG") -> bytes:
    """Draw a synthetic page with some text, so no real document is needed."""
    image = Image.new("RGB", (1200, 300), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 100), text, fill="black", font=ImageFont.load_default(size=48))
    buffer = io.BytesIO()
    image.save(buffer, format=file_format)
    return buffer.getvalue()


@needs_tesseract
def test_read_image_finds_the_text():
    result = read_image(make_sample_image("Bachelor of Science Anna Example"))
    assert "Bachelor" in result.text
    assert "Example" in result.text
    assert 0 <= result.confidence <= 100


@needs_tesseract
def test_read_document_reads_a_pdf():
    data = make_sample_image("Transcript of Records Anna Example", "PDF")
    result = read_document(data, "sample.pdf")
    assert "Transcript" in result.text
    assert "Example" in result.text