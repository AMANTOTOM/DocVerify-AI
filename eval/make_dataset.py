"""Create the synthetic test dataset: 24 documents as PNG images plus a labels file.

All names, institutions and numbers are invented. No real personal data is used.
Run:  python make_dataset.py
"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "dataset"
TODAY = "2026-12-25"  # the fixed date of every check, so results can be repeated


def degree(name, institution, date, grade, extra=""):
    lines = ["CERTIFICATE OF DEGREE"]
    if institution:
        lines.append(institution)
    lines += ["This certifies that", name, "has completed the Bachelor of Science in Computer Science"]
    if date:
        lines.append(f"Date of issue: {date}")
    lines += [f"Final grade: {grade}", "Grading scale: 1.0 (best) to 4.0 (lowest pass)"]
    return "\n".join(lines + ([extra] if extra else []))


def transcript(name, institution, date, grade, extra=""):
    lines = ["TRANSCRIPT OF RECORDS", institution]
    if name:
        lines.append(f"Student: {name}")
    lines += [f"Date of issue: {date}", "Mathematics 1.7", "Programming 2.0", "Databases 1.3"]
    lines += [f"Overall grade: {grade}", "Grading scale: 1.0 (best) to 4.0 (lowest pass)"]
    return "\n".join(lines + ([extra] if extra else []))


def language(name, institution, date, level, extra=""):
    lines = ["LANGUAGE CERTIFICATE", institution, f"{name} has passed the German language exam"]
    lines += [f"Level: {level}", f"Date of issue: {date}"]
    return "\n".join(lines + ([extra] if extra else []))


def passport(name, issued, expires):
    return "\n".join(
        ["PASSPORT", f"Name: {name}", "Nationality: Examplia",
         f"Date of issue: {issued}", f"Date of expiry: {expires}"]
    )


def cv(name, entries):
    return "\n".join(["CURRICULUM VITAE", name] + entries)


ENTRIES = ["2019 - 2022 Bachelor studies at Example University",
           "2022 - 2024 Software developer at Sample GmbH"]

# (category, type, expected status, rule that should be retrieved, fields, text)
D = "Degree certificate and transcript"
DOCS = [
    # valid
    ("valid", "degree_certificate", "verified", D,
     dict(name="Anna Beispiel", institution="Example University", date="15 July 2024", grade="1.7"),
     degree("Anna Beispiel", "Example University", "15 July 2024", "1.7")),
    ("valid", "degree_certificate", "verified", D,
     dict(name="Lena Probe", institution="Sample Technical University", date="30 June 2023", grade="2.3"),
     degree("Lena Probe", "Sample Technical University", "30 June 2023", "2.3")),
    ("valid", "transcript", "verified", D,
     dict(name="Max Mustermann", institution="Example University", date="20 March 2024", grade="2.0"),
     transcript("Max Mustermann", "Example University", "20 March 2024", "2.0")),
    ("valid", "transcript", "verified", D,
     dict(name="Eva Muster", institution="Sample Technical University", date="12 February 2025", grade="1.9"),
     transcript("Eva Muster", "Sample Technical University", "12 February 2025", "1.9")),
    ("valid", "language_certificate", "verified", "Language certificate",
     dict(name="Anna Beispiel", institution="Beispiel Language Institute", date="10 October 2025", language_level="B2"),
     language("Anna Beispiel", "Beispiel Language Institute", "10 October 2025", "B2")),
    ("valid", "language_certificate", "verified", "Language certificate",
     dict(name="Tom Testmann", institution="Example Language Centre", date="5 November 2025", language_level="C1"),
     language("Tom Testmann", "Example Language Centre", "5 November 2025", "C1")),
    ("valid", "passport", "verified", "Passport",
     dict(name="Max Mustermann", date="4 May 2021", valid_until="3 May 2031"),
     passport("Max Mustermann", "4 May 2021", "3 May 2031")),
    ("valid", "cv", "verified", "Curriculum vitae",
     dict(name="Lena Probe"), cv("Lena Probe", ENTRIES)),
    # missing information
    ("missing", "degree_certificate", "needs_review", D,
     dict(name="Paul Prueffall", date="1 June 2024", grade="2.7"),
     degree("Paul Prueffall", None, "1 June 2024", "2.7")),
    ("missing", "degree_certificate", "needs_review", D,
     dict(name="Mia Modell", institution="Example University", grade="1.3"),
     degree("Mia Modell", "Example University", None, "1.3")),
    ("missing", "transcript", "needs_review", D,
     dict(institution="Sample Technical University", date="9 September 2024", grade="2.5"),
     transcript(None, "Sample Technical University", "9 September 2024", "2.5")),
    ("missing", "cv", "needs_review", "Curriculum vitae",
     dict(name="Karl Kein"), "CURRICULUM VITAE\nKarl Kein\nSkills: Python, SQL, teamwork"),
    # expired
    ("expired", "passport", "rejected", "Passport",
     dict(name="Eva Muster", date="2 March 2014", valid_until="1 March 2024"),
     passport("Eva Muster", "2 March 2014", "1 March 2024")),
    ("expired", "passport", "rejected", "Passport",
     dict(name="Tom Testmann", date="16 September 2015", valid_until="15 September 2025"),
     passport("Tom Testmann", "16 September 2015", "15 September 2025")),
    ("expired", "language_certificate", "rejected", "Language certificate",
     dict(name="Lena Probe", institution="Beispiel Language Institute", date="14 June 2021", language_level="B2"),
     language("Lena Probe", "Beispiel Language Institute", "14 June 2021", "B2")),
    ("expired", "language_certificate", "rejected", "Language certificate",
     dict(name="Max Mustermann", institution="Example Language Centre", date="3 March 2023", language_level="C1"),
     language("Max Mustermann", "Example Language Centre", "3 March 2023", "C1")),
    # inconsistent
    ("inconsistent", "degree_certificate", "needs_review", "Grades",
     dict(name="Nina Zahl", institution="Example University", date="10 July 2024", grade="7.5"),
     degree("Nina Zahl", "Example University", "10 July 2024", "7.5")),
    ("inconsistent", "transcript", "needs_review", "Grades",
     dict(name="Otto Ordnung", institution="Sample Technical University", date="2 April 2024", grade="0.5"),
     transcript("Otto Ordnung", "Sample Technical University", "2 April 2024", "0.5")),
    ("inconsistent", "degree_certificate", "needs_review", "Dates and contradictions",
     dict(name="Rita Reihe", institution="Example University", date="15 July 2029", grade="2.0"),
     degree("Rita Reihe", "Example University", "15 July 2029", "2.0")),
    ("inconsistent", "language_certificate", "needs_review", "Dates and contradictions",
     dict(name="Sven Sorte", institution="Beispiel Language Institute", date="2 February 2031", language_level="B2"),
     language("Sven Sorte", "Beispiel Language Institute", "2 February 2031", "B2")),
    # manipulated: the document contradicts itself
    ("manipulated", "degree_certificate", "needs_review", "Dates and contradictions",
     dict(name="Uwe Unecht", institution="Example University", date="15 July 2024", grade="1.0"),
     degree("Uwe Unecht", "Example University", "15 July 2024", "1.0", "Result: FAILED")),
    ("manipulated", "transcript", "needs_review", "Dates and contradictions",
     dict(name="Anna Beispiel", institution="Example University", date="20 March 2024", grade="1.5"),
     transcript("Anna Beispiel", "Example University", "20 March 2024", "1.5", "Awarded to: Anne Beispel")),
    ("manipulated", "language_certificate", "needs_review", "Dates and contradictions",
     dict(name="Vera Vorlage", institution="Example Language Centre", date="8 August 2025", language_level="C2"),
     language("Vera Vorlage", "Example Language Centre", "8 August 2025", "C2", "Level: A1")),
    ("manipulated", "degree_certificate", "needs_review", "Dates and contradictions",
     dict(name="Willi Wandel", institution="Sample Technical University", date="15 July 2024", grade="2.1"),
     degree("Willi Wandel", "Sample Technical University", "15 July 2024", "2.1", "Date of issue: 15 July 2014")),
]


def draw(text, path):
    font = ImageFont.load_default(size=30)
    lines = text.split("\n")
    image = Image.new("RGB", (1300, 120 + 52 * len(lines)), "white")
    pen = ImageDraw.Draw(image)
    for number, line in enumerate(lines):
        pen.text((60, 60 + 52 * number), line, fill="black", font=font)
    image.save(path)


def main():
    OUT.mkdir(exist_ok=True)
    labels = []
    for number, (category, doc_type, status, rule, fields, text) in enumerate(DOCS, start=1):
        name = f"doc{number:02d}_{category}_{doc_type}.png"
        draw(text, OUT / name)
        labels.append(
            {
                "file": name,
                "category": category,
                "type": doc_type,
                "expected_status": status,
                "expected_rule": f"validity-rules.md / {rule}",
                "fields": fields,
                "text": text,
            }
        )
    (HERE / "labels.json").write_text(json.dumps(labels, indent=2), encoding="utf-8")
    print(f"Created {len(labels)} documents in {OUT} and labels.json")


if __name__ == "__main__":
    main()