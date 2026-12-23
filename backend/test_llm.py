import pytest

import llm


def test_every_prompt_file_can_be_loaded():
    paths = sorted(llm.PROMPTS_DIR.glob("*.v1.md"))
    assert len(paths) == 4
    for path in paths:
        system, user = llm.load_prompt(path.stem)
        assert system
        assert user


def test_values_are_put_into_the_prompt(monkeypatch):
    seen = {}

    def fake_chat(system, user):
        seen["user"] = user
        return '{"type": "cv", "confidence": 0.9, "reason": "test"}'

    monkeypatch.setattr(llm, "_chat", fake_chat)
    result = llm.run_prompt("classify.v1", text="Curriculum Vitae of Anna")
    assert result["type"] == "cv"
    assert "Curriculum Vitae of Anna" in seen["user"]
    assert "{text}" not in seen["user"]


def test_an_answer_that_is_not_json_raises_an_error(monkeypatch):
    monkeypatch.setattr(llm, "_chat", lambda system, user: "not json")
    with pytest.raises(llm.LLMError):
        llm.run_prompt("classify.v1", text="x")