"""Run the AI steps on an uploaded document: classify it and extract its fields."""

from datetime import UTC, datetime

from bson import ObjectId

from database import documents
from llm import LLMError, run_prompt

TYPES = [
    "degree_certificate",
    "transcript",
    "language_certificate",
    "passport",
    "cv",
    "other",
]
FIELDS = [
    "name",
    "institution",
    "date",
    "grade",
    "max_grade",
    "min_pass_grade",
    "language_level",
]

MAX_TEXT = 6000


def _confidence(value) -> float:
    try:
        return min(max(float(value), 0.0), 1.0)
    except (TypeError, ValueError):
        return 0.0


def _scalar(value):
    """Only simple values are kept; anything else from the model becomes None."""
    return value if value is None or isinstance(value, (str, int, float)) else None


def analyze_text(text: str) -> dict:
    """Classify the text and extract its fields. Raises LLMError if the model fails."""
    text = text[:MAX_TEXT]
    classified = run_prompt("classify.v1", text=text)
    document_type = classified.get("type")
    if document_type not in TYPES:
        document_type = "other"
    extracted = run_prompt("extract.v1", type=document_type, text=text)
    return {
        "type": document_type,
        "confidence": _confidence(classified.get("confidence")),
        "fields": {name: _scalar(extracted.get(name)) for name in FIELDS},
    }


def analyze_document(document_id: str) -> None:
    """Background job: analyze one stored document and save the result."""
    document = documents.find_one({"_id": ObjectId(document_id)})
    if document is None:
        return
    text = document.get("ocr_text", "")
    if document.get("ocr_status") != "done" or not text.strip():
        result = {"ai_status": "skipped"}
    else:
        try:
            result = {"ai_status": "done", "ai_result": analyze_text(text)}
        except LLMError:
            result = {"ai_status": "failed"}
    result["ai_at"] = datetime.now(UTC)
    documents.update_one({"_id": document["_id"]}, {"$set": result})