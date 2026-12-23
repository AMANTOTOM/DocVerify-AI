"""Talk to the language model and read the versioned prompt templates."""

import json
import os
import urllib.request
from pathlib import Path

LLM_URL = os.getenv("LLM_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:3b")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))
PROMPTS_DIR = Path(
    os.getenv("PROMPTS_DIR", Path(__file__).resolve().parent.parent / "prompts")
)


class LLMError(Exception):
    """The model could not be reached or did not return valid JSON."""


def load_prompt(name: str) -> tuple[str, str]:
    """Read a prompt file (for example "classify.v1") and return system and user text."""
    raw = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
    system, user = raw.split("System:", 1)[1].split("User:", 1)
    return system.strip(), user.strip()


def _chat(system: str, user: str) -> str:
    """Send one request to the model and return the text of its answer."""
    body = json.dumps(
        {
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "format": "json",
            "stream": False,
            "options": {"temperature": 0},
        }
    ).encode()
    request = urllib.request.Request(
        f"{LLM_URL}/api/chat", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=LLM_TIMEOUT) as response:
            return json.load(response)["message"]["content"]
    except (OSError, KeyError, ValueError) as error:
        raise LLMError(f"The language model did not answer: {error}") from error


def run_prompt(name: str, **values: str) -> dict:
    """Fill a prompt template, ask the model and return its JSON answer as a dict."""
    system, user = load_prompt(name)
    for key, value in values.items():
        user = user.replace("{" + key + "}", value)
    try:
        result = json.loads(_chat(system, user))
    except json.JSONDecodeError as error:
        raise LLMError("The language model did not return valid JSON") from error
    if not isinstance(result, dict):
        raise LLMError("The language model did not return a JSON object")
    return result