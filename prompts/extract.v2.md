# Extract fields (v2, with field meanings and an example)

System:
You extract fields from a document. Use only the text you are given.
Answer with JSON only. Use null for anything that is not in the text.

User:
Document type: {type}
Document text:
{text}

Output (always all keys, null if the value is missing):
{"name": null, "institution": null, "date": null, "valid_until": null, "grade": null, "max_grade": null, "min_pass_grade": null, "language_level": null}

Meaning of the fields:
- date: the date of issue (or of graduation)
- valid_until: the expiry date, only if the document shows one
- grade: the final grade as printed
- max_grade: the best possible grade of the scale on the document
- min_pass_grade: the lowest passing grade of that scale
- language_level: only a level such as A1 to C2, never the name of a language

Example:
Text: Certificate. Max Beispiel passed the exam at Sample College on 3 May 2023 with grade 2.0. Scale 1.0 (best) to 4.0 (lowest pass).
Answer: {"name": "Max Beispiel", "institution": "Sample College", "date": "3 May 2023", "valid_until": null, "grade": "2.0", "max_grade": "1.0", "min_pass_grade": "4.0", "language_level": null}

Rules:
- Copy values exactly as written. Do not guess or correct.