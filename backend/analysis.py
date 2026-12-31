"""Run the AI steps on an uploaded document: classify it, extract its fields, verify it."""

import json
from datetime import UTC, date, datetime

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
    "valid_until",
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
# Final configuration from the evaluation (setting E)
EXTRACT_PROMPT = "extract.v2"
VERIFY_PROMPT = "verify.v2"
TOP_K = 4


def _confidence(value) -> float:
    try:
        return min(max(float(value), 0.0), 1.0)
    except (TypeError, ValueError):
        return 0.0


def _scalar(value):
    """Only simple values are kept; anything else from the model becomes None."""
    return value if value is None or isinstance(value, (str, int, float)) else None


def analyze_text(text: str, extract_prompt: str = "extract.v1") -> dict:
    """Classify the text and extract its fields. Raises LLMError if the model fails."""
    text = text[:MAX_TEXT]
    classified = run_prompt("classify.v1", text=text)
    document_type = classified.get("type")
    if document_type not in TYPES:
        document_type = "other"
    extracted = run_prompt(extract_prompt, type=document_type, text=text)
    return {
        "type": document_type,
        "confidence": _confidence(classified.get("confidence")),
        "fields": {name: _scalar(extracted.get(name)) for name in FIELDS},
    }


def _number(value) -> float | None:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def convert_grade(fields: dict) -> dict | None:
    """Estimate the German grade with the modified Bavarian formula, or None if it cannot be calculated."""
    best = _number(fields.get("max_grade"))
    lowest = _number(fields.get("min_pass_grade"))
    achieved = _number(fields.get("grade"))
    if best is None or lowest is None or achieved is None or best == lowest:
        return None
    if not min(best, lowest) <= achieved <= max(best, lowest):
        return None
    value = 1 + 3 * (best - achieved) / (best - lowest)
    return {
        "value": round(value, 1),
        "formula": f"1 + 3 * ({best:g} - {achieved:g}) / ({best:g} - {lowest:g})",
        "source": "grade-conversion.md / Formula",
    }


DATE_FORMATS = ("%d %B %Y", "%Y-%m-%d", "%d.%m.%Y", "%B %d, %Y")


def _parse_date(value) -> date | None:
    if not isinstance(value, str):
        return None
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), date_format).date()
        except ValueError:
            continue
    return None


def date_checks(document_type: str, fields: dict, today: str) -> list[str]:
    """Facts about the dates, computed in code because a small model is weak at date maths."""
    now = date.fromisoformat(today)
    issued = _parse_date(fields.get("date"))
    expires = _parse_date(fields.get("valid_until"))
    facts = []
    if expires:
        word = "after" if expires > now else "before"
        state = "valid" if expires > now else "expired"
        facts.append(f"The expiry date {expires.isoformat()} is {word} today ({today}). The document is {state}.")
    if issued and issued > now:
        facts.append(f"The issue date {issued.isoformat()} is after today ({today}).")
    elif issued and document_type == "language_certificate":
        days = (now - issued).days
        state = "too old" if days > 730 else "still valid"
        facts.append(f"The certificate was issued {days} days ago. Two years are 730 days. It is {state}.")
    if issued and expires and expires < issued:
        facts.append("The expiry date is before the issue date.")
    return facts


def _find_rules(document_type: str, fields: dict, top_k: int = 2) -> list[dict]:
    """Retrieve the knowledge chunks that apply to this document."""
    name = document_type.replace("_", " ")
    queries = [
        f"Rules for a {name} document",
        f"Validity and consistency rules for a {name}",
    ]
    if fields.get("grade") is not None:
        queries.append("How to convert a grade to the German scale")
    chunks, seen = [], set()
    for query in queries:
        for chunk in search_knowledge(query, limit=top_k):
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


def verify(
    document_type: str,
    fields: dict,
    ocr_confidence: float | None,
    *,
    verify_prompt: str = "verify.v1",
    top_k: int = 2,
    today: str | None = None,
    computed_checks: bool = False,
    enforce_dates: bool = False,
) -> dict:
    """Check the fields against the retrieved rules. Every finding must cite a source."""
    chunks = _find_rules(document_type, fields, top_k)
    context = "\n\n".join(f"[{c['source']} / {c['heading']}]\n{c['text']}" for c in chunks)
    known = {f"{c['source']} / {c['heading']}" for c in chunks}
    checked_fields = {
        "document_type": document_type,
        "today": today or date.today().isoformat(),
        **fields,
    }
    facts = []
    if computed_checks:
        facts = date_checks(document_type, fields, checked_fields["today"])
        if facts:
            context += "\n\n[computed-checks / Dates]\n" + "\n".join(facts)
            known.add("computed-checks / Dates")
    answer = run_prompt(verify_prompt, fields=json.dumps(checked_fields), context=context)
    findings = []
    raw_findings = answer.get("findings") or []
    for finding in raw_findings:
        if not isinstance(finding, dict) or not finding.get("statement"):
            continue
        source = _match_source(finding.get("source"), known)
        if source is not None:
            findings.append({"statement": str(finding["statement"]), "source": source})
    status = answer.get("status")
    if status not in STATUSES or not findings:
        status = "needs_review"
    hard = [f for f in facts if f.endswith(("The document is expired.", "It is too old."))]
    if enforce_dates and hard:
        # An expired document or an old language certificate is proven by the code, so the model cannot overrule it.
        status = "rejected"
        if not any(item["source"] == "computed-checks / Dates" for item in findings):
            findings.append({"statement": hard[0], "source": "computed-checks / Dates"})    
    if status == "verified" and (ocr_confidence is None or ocr_confidence < MIN_OCR_CONFIDENCE):
        status = "needs_review"
    return {
        "status": status,
        "confidence": _confidence(answer.get("confidence")),
        "findings": findings,
        "sources": sorted(known),
        "dropped": len(raw_findings) - len(findings),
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
                       analysis = analyze_text(text, extract_prompt=EXTRACT_PROMPT)
        except LLMError:
            result = {"ai_status": "failed"}
        else:
            converted = convert_grade(analysis["fields"])
            if converted:
                analysis["converted_grade"] = converted
            try:
                analysis["verification"] = verify(
                    analysis["type"],
                    analysis["fields"],
                    document.get("ocr_confidence"),
                    verify_prompt=VERIFY_PROMPT,
                    top_k=TOP_K,
                    computed_checks=True,
                    enforce_dates=True,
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