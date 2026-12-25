"""Run the AI steps on an uploaded document: classify it, extract its fields, verify it."""

import json
from datetime import UTC, datetime

from bson import ObjectId

from database import documents
from llm import LLMError, run_prompt
from rag import search_knowledge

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
STATUSES = ["verified", "needs_review", "rejected"]
# Below this OCR confidence (0 to 100) a document is never marked as verified.
MIN_OCR_CONFIDENCE = 60.0
# The model has a small context window, so only the start of long texts is used.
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


def _find_rules(document_type: str, fields: dict) -> list[dict]:
    """Retrieve the knowledge chunks that apply to this document."""
    queries = [f"Rules for a {document_type.replace('_', ' ')} document"]
    if fields.get("grade") is not None:
        queries.append("How to convert a grade to the German scale")
    chunks, seen = [], set()
    for query in queries:
        for chunk in search_knowledge(query, limit=2):
            key = (chunk["source"], chunk["heading"])
            if key not in seen:
                seen.add(key)
                chunks.append(chunk)
    return chunks


def _match_source(source, known: set[str]) -> str | None:
    """Return the known 'file / heading' that the model meant, or None."""
    if not isinstance(source, str) or not source.strip():
        return None
    wanted = source.strip().lower()
    for key in sorted(known):
        if wanted in key.lower() or key.lower() in wanted:
            return key
    return None


def verify(document_type: str, fields: dict, ocr_confidence: float | None) -> dict:
    """Check the fields against the retrieved rules. Every finding must cite a source."""
    chunks = _find_rules(document_type, fields)
    context = "\n\n".join(f"[{c['source']} / {c['heading']}]\n{c['text']}" for c in chunks)
    answer = run_prompt(
        "verify.v1",
        fields=json.dumps({"document_type": document_type, **fields}),
        context=context,
    )
    known = {f"{c['source']} / {c['heading']}" for c in chunks}
    findings = []
    for finding in answer.get("findings") or []:
        if not isinstance(finding, dict) or not finding.get("statement"):
            continue
        source = _match_source(finding.get("source"), known)
        if source is not None:
            findings.append({"statement": str(finding["statement"]), "source": source})
    status = answer.get("status")
    if status not in STATUSES or not findings:
        status = "needs_review"
    if status == "verified" and (ocr_confidence is None or ocr_confidence < MIN_OCR_CONFIDENCE):
        status = "needs_review"
    return {
        "status": status,
        "confidence": _confidence(answer.get("confidence")),
        "findings": findings,
        "sources": sorted(known),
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
            analysis = analyze_text(text)
        except LLMError:
            result = {"ai_status": "failed"}
        else:
            try:
                analysis["verification"] = verify(
                    analysis["type"], analysis["fields"], document.get("ocr_confidence")
                )
            except LLMError:
                analysis["verification"] = {
                    "status": "needs_review",
                    "confidence": 0.0,
                    "findings": [],
                    "sources": [],
                }
            result = {"ai_status": "done", "ai_result": analysis}
    result["ai_at"] = datetime.now(UTC)
    documents.update_one({"_id": document["_id"]}, {"$set": result})