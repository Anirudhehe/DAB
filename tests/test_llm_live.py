"""Milestone 3 acceptance: a real API call, not a stub.

Skipped automatically unless real credentials are present in the environment.
Run explicitly with:  python -m pytest tests/test_llm_live.py -s
"""

from __future__ import annotations

import pytest

from agents.store_manager import LLMStoreManagerAgent
from config import load_config
from llm.model_client import ModelClient
from simulation.executor import build_observation
from simulation.scenarios import build_initial_state, get_scenario
from simulation.scheduler import SimulationRunner

_llm_config = load_config().llm

pytestmark = pytest.mark.skipif(
    not _llm_config.is_configured,
    reason="LLM credentials are not configured in the environment",
)


def test_live_store_manager_returns_a_usable_action():
    state = build_initial_state(get_scenario("normal_demand"), 10)
    state.product("rice").demand = 8

    agent = LLMStoreManagerAgent(ModelClient(_llm_config))
    action = agent.decide(build_observation(state))

    print(f"\nmodel={_llm_config.model} provider={_llm_config.provider}")
    print(f"action={action}")
    print(f"stats={agent.stats}")

    assert agent.stats.requests == 1
    assert agent.stats.api_errors == 0, f"live API call failed: {agent.stats}"
    assert action.action in {"request_inventory", "wait"}


def test_live_llm_agent_drives_a_real_simulation():
    """Three live rounds through the full round sequence."""
    agent = LLMStoreManagerAgent(ModelClient(_llm_config))
    runner = SimulationRunner(
        get_scenario("normal_demand"), store_manager=agent, seed=42, rounds=3
    )
    runner.run()

    print(f"\nstats={agent.stats}")
    print(f"metrics={runner.last_metrics}")

    assert agent.stats.requests == 3
    assert agent.stats.fallbacks == 0, f"a round needed the fallback: {agent.stats}"
    assert runner.state.round_no == 3
    assert 0.0 <= runner.last_metrics["customer_fulfillment_rate"] <= 1.0
