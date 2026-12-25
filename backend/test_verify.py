import analysis

CHUNKS = [
    {"source": "grade-conversion.md", "heading": "Formula", "text": "x = 1 + 3 * ..."},
    {"source": "document-requirements.md", "heading": "Required", "text": "A table"},
]
GOOD = {
    "status": "verified",
    "confidence": 0.9,
    "findings": [
        {"statement": "The formula applies", "source": "grade-conversion.md / Formula"},
        {"statement": "Made up", "source": "other-file.md / Nothing"},
    ],
}


def prepare(monkeypatch, answer):
    monkeypatch.setattr(analysis, "search_knowledge", lambda query, limit=3: CHUNKS)
    monkeypatch.setattr(analysis, "run_prompt", lambda name, **values: answer)


def test_only_findings_with_a_known_source_are_kept(monkeypatch):
    prepare(monkeypatch, GOOD)
    result = analysis.verify("degree_certificate", {"grade": 1.7}, 90.0)
    assert result["status"] == "verified"
    assert result["findings"] == [
        {"statement": "The formula applies", "source": "grade-conversion.md / Formula"}
    ]
    assert "grade-conversion.md / Formula" in result["sources"]


def test_a_source_with_only_the_file_name_is_matched(monkeypatch):
    answer = {
        "status": "verified",
        "confidence": 0.8,
        "findings": [{"statement": "Listed as required", "source": "document-requirements.md"}],
    }
    prepare(monkeypatch, answer)
    result = analysis.verify("cv", {}, 90.0)
    assert result["findings"][0]["source"] == "document-requirements.md / Required"


def test_low_ocr_confidence_is_never_verified(monkeypatch):
    prepare(monkeypatch, GOOD)
    assert analysis.verify("cv", {}, 40.0)["status"] == "needs_review"
    assert analysis.verify("cv", {}, None)["status"] == "needs_review"


def test_no_valid_finding_means_needs_review(monkeypatch):
    answer = {
        "status": "verified",
        "confidence": 0.9,
        "findings": [{"statement": "No source", "source": ""}],
    }
    prepare(monkeypatch, answer)
    assert analysis.verify("cv", {}, 90.0)["status"] == "needs_review"


def test_an_unknown_status_means_needs_review(monkeypatch):
    prepare(monkeypatch, {**GOOD, "status": "great"})
    assert analysis.verify("cv", {}, 90.0)["status"] == "needs_review"
    