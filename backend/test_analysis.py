import pytest

import analysis
from llm import LLMError


def test_text_is_classified_and_fields_are_extracted(monkeypatch):
    def fake_prompts(name, **values):
        if name == "classify.v1":
            return {"type": "transcript", "confidence": 1.7, "reason": "test"}
        return {"name": "Anna", "grade": 1.7, "institution": ["a", "b"], "extra": "x"}

    monkeypatch.setattr(analysis, "run_prompt", fake_prompts)
    result = analysis.analyze_text("some text")
    assert result["type"] == "transcript"
    assert result["confidence"] == 1.0
    assert result["fields"]["name"] == "Anna"
    assert result["fields"]["grade"] == 1.7
    assert result["fields"]["institution"] is None
    assert result["fields"]["date"] is None
    assert "extra" not in result["fields"]


def test_grade_is_converted_with_the_bavarian_formula():
    assert analysis.convert_grade({"grade": "75", "max_grade": "100", "min_pass_grade": "50"})["value"] == 2.5
    assert analysis.convert_grade({"grade": 85, "max_grade": 100, "min_pass_grade": 50})["value"] == 1.9
    assert analysis.convert_grade({"grade": 60, "max_grade": 100, "min_pass_grade": 50})["value"] == 3.4


def test_grade_with_a_comma_on_the_german_scale():
    result = analysis.convert_grade({"grade": "1,7", "max_grade": "1,0", "min_pass_grade": "4,0"})
    assert result["value"] == 1.7
    assert result["source"] == "grade-conversion.md / Formula"


def test_grade_is_not_converted_when_it_cannot_be_calculated():
    assert analysis.convert_grade({"grade": 40, "max_grade": 100, "min_pass_grade": 50}) is None
    assert analysis.convert_grade({"grade": 75}) is None
    assert analysis.convert_grade({"grade": "A", "max_grade": 100, "min_pass_grade": 50}) is None
    assert analysis.convert_grade({"grade": 3, "max_grade": 5, "min_pass_grade": 5}) is None


def test_unknown_type_becomes_other(monkeypatch):
    def fake_prompts(name, **values):
        if name == "classify.v1":
            return {"type": "pizza", "confidence": "high"}
        return {}

    monkeypatch.setattr(analysis, "run_prompt", fake_prompts)
    result = analysis.analyze_text("x")
    assert result["type"] == "other"
    assert result["confidence"] == 0.0


def test_a_model_error_is_passed_on(monkeypatch):
    def broken(name, **values):
        raise LLMError("down")

    monkeypatch.setattr(analysis, "run_prompt", broken)
    with pytest.raises(LLMError):
        analysis.analyze_text("x")
        