# Extract fields (v1)

System:
You extract fields from a document. Use only the text you are given.
Answer with JSON only. Use null for anything that is not in the text.

User:
Document type: {type}
Document text:
{text}

Output:
{"name": null, "institution": null, "date": null, "grade": null, "max_grade": null, "min_pass_grade": null, "language_level": null}

Rules:
- Copy values exactly as written. Do not guess or correct.
- Missing value means null.