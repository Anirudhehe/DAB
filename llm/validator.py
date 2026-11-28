"""Turn raw model text into a validated core Action.

Models wrap JSON in prose or code fences often enough that the extractor has to
tolerate it; everything after extraction is strict.
"""

from __future__ import annotations

import json
import re

from pydantic import ValidationError

from llm.schemas import LLMAction
from simulation.executor import Action

_FENCED_JSON = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


class ActionParseError(ValueError):
    """The model response could not be turned into an action."""


def extract_json(text: str) -> dict:
    """Pull a JSON object out of the model's text."""
    if not text or not text.strip():
        raise ActionParseError("empty response")

    fenced = _FENCED_JSON.search(text)
    candidate = fenced.group(1) if fenced else text

    start, end = candidate.find("{"), candidate.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ActionParseError("no JSON object found")

    try:
        data = json.loads(candidate[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ActionParseError(f"invalid JSON: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise ActionParseError("response was not a JSON object")
    return data


def parse_action(text: str) -> Action:
    """Parse and schema-validate model text. Structural checks happen later."""
    try:
        response = LLMAction.model_validate(extract_json(text))
    except ValidationError as exc:
        raise ActionParseError(
            f"schema mismatch ({exc.error_count()} problem(s))"
        ) from exc
    return response.to_action()
