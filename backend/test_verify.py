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

def test_dropped_findings_are_counted(monkeypatch):
    prepare(monkeypatch, GOOD)
    assert analysis.verify("cv", {}, 90.0)["dropped"] == 1


def test_date_checks_find_an_expired_passport():
    facts = analysis.date_checks("passport", {"valid_until": "1 March 2024"}, "2026-12-25")
    assert "expired" in facts[0]


def test_date_checks_find_an_old_language_certificate():
    facts = analysis.date_checks("language_certificate", {"date": "14 June 2021"}, "2026-12-25")
    assert "too old" in facts[0]


def test_date_checks_find_a_future_date_and_ignore_unknown_formats():
    facts = analysis.date_checks("degree_certificate", {"date": "15 July 2029"}, "2026-12-25")
    assert "after today" in facts[0]
    assert analysis.date_checks("cv", {"date": "sometime"}, "2026-12-25") == []


def test_computed_facts_can_be_cited(monkeypatch):
    answer = {
        "status": "rejected",
        "confidence": 0.9,
        "findings": [{"statement": "Expired", "source": "computed-checks / Dates"}],
    }
    prepare(monkeypatch, answer)
    result = analysis.verify(
        "passport", {"valid_until": "1 March 2024"}, 90.0, computed_checks=True, today="2026-12-25"
    )
    assert result["status"] == "rejected"
    assert result["findings"][0]["source"] == "computed-checks / Dates"


def test_enforced_date_rule_overrules_the_model(monkeypatch):
    answer = {"status": "needs_review", "confidence": 0.5,
              "findings": [{"statement": "x", "source": "validity-rules.md / Passport"}]}
    prepare(monkeypatch, answer)
    result = analysis.verify(
        "passport", {"valid_until": "1 March 2024"}, 90.0,
        computed_checks=True, enforce_dates=True, today="2026-12-25",
    )
    assert result["status"] == "rejected"
    assert result["findings"][-1]["source"] == "computed-checks / Dates"


def test_date_rule_is_off_by_default(monkeypatch):
    answer = {"status": "needs_review", "confidence": 0.5,
              "findings": [{"statement": "x", "source": "validity-rules.md / Passport"}]}
    prepare(monkeypatch, answer)
    result = analysis.verify(
        "passport", {"valid_until": "1 March 2024"}, 90.0, computed_checks=True, today="2026-12-25"
    )
    assert result["status"] == "needs_review"