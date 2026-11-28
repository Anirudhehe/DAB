"""Milestone 3 unit tests: parsing, validation, retries, fallback, secrets.

These stub the network on purpose — they cover the logic around the call, not
the call itself. Live integration is covered by tests/test_llm_live.py.
"""

from __future__ import annotations

import httpx
import pytest

from agents.store_manager import LLMStoreManagerAgent, StoreManagerAgent
from config import LLMConfig
from llm.model_client import LLMError, ModelClient
from llm.validator import ActionParseError, extract_json, parse_action
from simulation.executor import Action, build_observation
from simulation.scenarios import build_initial_state, get_scenario

VALID_RESPONSE = {
    "choices": [
        {"message": {"content": '{"action": "wait", "reason": "covered"}'}}
    ],
    "usage": {"prompt_tokens": 120, "completion_tokens": 8},
}


def make_config(**overrides) -> LLMConfig:
    values = {
        "provider": "test",
        "model": "test-model",
        "api_key": "secret-key-123",
        "base_url": "https://example.test/v1",
        "timeout": 5,
        "max_retries": 2,
    }
    values.update(overrides)
    return LLMConfig(**values)


def make_client(handler, **overrides) -> ModelClient:
    return ModelClient(make_config(**overrides), transport=httpx.MockTransport(handler))


def observation():
    state = build_initial_state(get_scenario("normal_demand"), 10)
    state.product("rice").demand = 8
    return build_observation(state)


# -- parsing --------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        '{"action": "wait", "reason": "fine"}',
        '```json\n{"action": "wait"}\n```',
        'Sure, here is my decision:\n{"action": "wait"}\nHope that helps!',
    ],
)
def test_parses_json_however_the_model_wraps_it(text):
    action = parse_action(text)
    assert action.action == "wait"
    assert isinstance(action, Action)


@pytest.mark.parametrize(
    "text",
    ["", "   ", "no json here", '{"action": "dance"}'],
)
def test_rejects_unusable_responses(text):
    with pytest.raises(ActionParseError):
        parse_action(text)


def test_extract_json_finds_an_object_in_prose():
    assert extract_json('result: {"action": "wait"} done') == {"action": "wait"}


# -- client behaviour -----------------------------------------------------


def test_client_returns_content_and_usage():
    def handler(request):
        assert request.headers["Authorization"] == "Bearer secret-key-123"
        return httpx.Response(200, json=VALID_RESPONSE)

    client = make_client(handler)
    assert client.complete([{"role": "user", "content": "hi"}]).startswith("{")
    assert client.last_prompt_tokens == 120
    assert client.last_completion_tokens == 8
    assert client.last_latency_ms >= 0


def test_client_retries_transient_errors_then_succeeds():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, json={"error": "slow down"})
        return httpx.Response(200, json=VALID_RESPONSE)

    client = make_client(handler, max_retries=1)
    assert client.complete([{"role": "user", "content": "hi"}])
    assert calls["n"] == 2


def test_client_gives_up_after_retries():
    def handler(request):
        return httpx.Response(503, text="unavailable")

    with pytest.raises(LLMError):
        make_client(handler, max_retries=1).complete([{"role": "user", "content": "hi"}])


def test_client_does_not_retry_auth_failures():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(401, text="invalid api key")

    with pytest.raises(LLMError):
        make_client(handler).complete([{"role": "user", "content": "hi"}])
    assert calls["n"] == 1


def test_client_reports_timeouts():
    def handler(request):
        raise httpx.TimeoutException("too slow")

    with pytest.raises(LLMError):
        make_client(handler, max_retries=0).complete([{"role": "user", "content": "hi"}])


def test_api_key_is_never_in_error_messages():
    def handler(request):
        return httpx.Response(401, text="bad key secret-key-123 rejected")

    with pytest.raises(LLMError) as excinfo:
        make_client(handler).complete([{"role": "user", "content": "hi"}])
    assert "secret-key-123" not in str(excinfo.value)


def test_malformed_success_payload_is_an_error():
    def handler(request):
        return httpx.Response(200, json={"unexpected": True})

    with pytest.raises(LLMError):
        make_client(handler).complete([{"role": "user", "content": "hi"}])


# -- agent integration (stubbed network) ----------------------------------


def test_llm_agent_uses_a_valid_model_action():
    def handler(request):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"action": "request_inventory", '
                            '"target": "rice", "quantity": 6, "reason": "low"}'
                        }
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            },
        )

    agent = LLMStoreManagerAgent(make_client(handler))
    action = agent.decide(observation())

    assert action == Action(
        action="request_inventory", target="rice", quantity=6, reason="low"
    )
    assert agent.stats.valid == 1
    assert agent.stats.fallbacks == 0


def test_llm_agent_rejects_structurally_invalid_actions():
    """Schema-valid JSON that breaks a rule (unknown product / no quantity)."""
    payloads = [
        '{"action": "request_inventory", "target": "gold", "quantity": 5}',
        '{"action": "request_inventory"}',  # no target, zero quantity
        '{"action": "request_inventory", "target": "rice", "quantity": 0}',
    ]
    for content in payloads:
        def handler(request, content=content):
            return httpx.Response(
                200, json={"choices": [{"message": {"content": content}}]}
            )

        agent = LLMStoreManagerAgent(make_client(handler))
        action = agent.decide(observation())

        assert action.action in {"request_inventory", "wait"}  # came from the fallback
        assert agent.stats.parse_failures == 1
        assert agent.stats.fallbacks == 1
        assert "deterministic fallback" in action.reason


def test_llm_agent_falls_back_when_the_api_fails():
    def handler(request):
        return httpx.Response(500, text="boom")

    fallback = StoreManagerAgent()
    agent = LLMStoreManagerAgent(make_client(handler, max_retries=0), fallback=fallback)
    action = agent.decide(observation())

    expected = fallback.decide(observation())
    assert (action.action, action.target, action.quantity) == (
        expected.action,
        expected.target,
        expected.quantity,
    )
    assert agent.stats.api_errors == 1
    assert agent.stats.fallbacks == 1
    assert agent.stats.valid == 0


def test_llm_agent_falls_back_on_garbage_text():
    def handler(request):
        return httpx.Response(
            200, json={"choices": [{"message": {"content": "I cannot help with that."}}]}
        )

    agent = LLMStoreManagerAgent(make_client(handler))
    agent.decide(observation())
    assert agent.stats.parse_failures == 1
    assert agent.stats.valid_rate == 0.0
