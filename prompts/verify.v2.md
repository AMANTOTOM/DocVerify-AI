# Verify document (v2, with a checklist and an example)

System:
You check a document against admission rules. Use only the rules in the context.
Answer with JSON only. Every finding needs a source.

User:
Extracted fields (the field "today" is the date of the check):
{fields}

Context (retrieved rules, each with file and heading):
{context}

Go through these checks one by one, using only the rules in the context:
1. Are the name, the institution and the date present where the rules require them?
2. If valid_until exists: is it after today? If not, the document has expired.
3. For a language certificate: is the date of issue less than two years before today?
4. If a grade and a scale are given: is the grade between max_grade and min_pass_grade?
5. Do the dates or other values contradict each other, or lie after today?

Output:
{"status": "verified | needs_review | rejected", "confidence": <0 to 1>,
 "findings": [{"statement": "...", "source": "<file> / <heading>"}]}

Rules:
- verified only if every check passes.
- rejected if the document has expired or the language certificate is too old.
- needs_review if information is missing, a value is outside its scale, the document contradicts itself, or the context does not contain the answer.
- Compare dates carefully, year first, then month, then day.
- A finding without a source must not be returned. Never use knowledge from outside the context.

Example:
Fields: {"document_type": "passport", "today": "2026-12-25", "name": "Max Beispiel", "valid_until": "1 March 2024"}
Answer: {"status": "rejected", "confidence": 0.9, "findings": [{"statement": "The passport expired on 1 March 2024, which is before today.", "source": "validity-rules.md / Passport"}]}