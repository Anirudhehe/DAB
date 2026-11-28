"""Milestone 1 tests: simulation core, resource constraints, determinism."""

from __future__ import annotations

import pytest

from agents.base_agent import Agent
from agents.store_manager import StoreManagerAgent
from simulation.executor import Action, validate_action
from simulation.scenarios import build_initial_state, get_scenario
from simulation.scheduler import SimulationRunner


class BadStoreManager(Agent):
    """Always requests a product that does not exist."""

    name = "bad_store_manager"

    def observe(self, state):
        return None

    def decide(self, observation):
        return Action(action="request_inventory", target="gold", quantity=5)


class OverRequestingManager(Agent):
    """Requests far more than the supplier holds."""

    name = "over_requesting_manager"

    def observe(self, state):
        return None

    def decide(self, observation):
        return Action(action="request_inventory", target="rice", quantity=10**6)


def make_runner(seed: int = 42, rounds: int = 10, store_manager=None):
    return SimulationRunner(
        get_scenario("normal_demand"),
        store_manager=store_manager,
        seed=seed,
        rounds=rounds,
    )


def snapshot(state) -> dict:
    return {
        "round": state.round_no,
        "products": {
            name: (
                p.store_inventory,
                p.supplier_stock,
                p.pending_delivery,
                p.demand,
                p.fulfilled,
                p.unfulfilled,
                p.delivered,
            )
            for name, p in state.products.items()
        },
        "counters": (
            state.total_demand,
            state.total_fulfilled,
            state.total_requested,
            state.total_supplier_fulfilled,
            state.total_delivered,
            state.total_stockout,
            state.total_actions,
            state.invalid_actions,
        ),
        "events": [(e.round_no, e.message) for e in state.events],
    }


# -- acceptance: runs without an LLM -------------------------------------


def test_runs_ten_rounds_without_llm():
    runner = make_runner(rounds=10)
    state = runner.run()
    assert state.round_no == 10
    assert len(runner.metrics_history) == 10
    assert state.events  # events were recorded


# -- acceptance: resource constraints hold every round -------------------


@pytest.mark.parametrize("seed", [1, 7, 42, 99, 2024])
def test_resource_constraints_hold_every_round(seed):
    runner = make_runner(seed=seed, rounds=10)
    for _ in range(10):
        runner.run_round()
        state = runner.state

        for product in state.products.values():
            assert product.store_inventory >= 0, "store inventory went negative"
            assert product.supplier_stock >= 0, "supplier stock went negative"
            assert product.pending_delivery >= 0
            assert product.delivered >= 0
            assert product.fulfilled <= product.demand, "fulfilled exceeded demand"
            assert product.unfulfilled == product.demand - product.fulfilled

        # Delivery never exceeds capacity in a round.
        assert state.delivery_used <= state.delivery_capacity
        # Delivery never exceeds what the supplier released.
        assert state.total_delivered <= state.total_supplier_fulfilled
        # Supplier never fulfils more than was requested.
        assert state.total_supplier_fulfilled <= state.total_requested
        # Customers never receive more than total demand.
        assert state.total_fulfilled <= state.total_demand


# -- acceptance: determinism ---------------------------------------------


def test_same_seed_and_decisions_produce_identical_results():
    first = make_runner(seed=123, rounds=10).run()
    second = make_runner(seed=123, rounds=10).run()
    assert snapshot(first) == snapshot(second)


def test_different_seeds_produce_different_demand():
    first = make_runner(seed=1, rounds=10).run()
    second = make_runner(seed=2, rounds=10).run()
    assert snapshot(first) != snapshot(second)


# -- action validation ----------------------------------------------------


def test_wait_action_is_valid():
    sim_state = build_initial_state(get_scenario("normal_demand"), 10)
    ok, _ = validate_action(sim_state.products, Action(action="wait"))
    assert ok


def test_unknown_action_and_product_are_invalid():
    sim_state = build_initial_state(get_scenario("normal_demand"), 10)
    assert validate_action(sim_state.products, Action(action="dance"))[0] is False
    assert validate_action(
        sim_state.products, Action(action="request_inventory", target="gold", quantity=5)
    )[0] is False
    assert validate_action(
        sim_state.products, Action(action="request_inventory", target="rice", quantity=0)
    )[0] is False


def test_invalid_action_is_rejected_and_counted_not_applied():
    runner = make_runner(rounds=1, store_manager=BadStoreManager())
    runner.run_round()
    assert runner.state.total_actions == 1
    assert runner.state.invalid_actions == 1
    assert runner.state.total_requested == 0
    assert any("Invalid action rejected" in e.message for e in runner.state.events)


def test_over_requesting_is_business_rejected_by_supplier():
    """Requesting more than the supplier holds is valid but partly rejected."""
    runner = make_runner(rounds=1, store_manager=OverRequestingManager())
    runner.run_round()
    state = runner.state

    assert state.invalid_actions == 0  # structurally valid, just unavailable
    assert state.product("rice").supplier_stock == 0
    assert state.total_supplier_fulfilled <= state.total_requested
    assert any("rejected" in e.message for e in state.events)


def test_default_store_manager_is_deterministic_agent():
    assert isinstance(StoreManagerAgent(), Agent)


# -- acceptance: the agent's decision is visible in the event log ---------


def test_store_manager_reason_is_recorded_in_the_event_log():
    runner = make_runner(rounds=1)
    runner.run_round()
    requests = [
        event.message
        for event in runner.state.events
        if event.message.startswith("Store Manager requested")
    ]
    assert requests, "expected a request in round 1"
    assert "Ordering to cover expected demand" in requests[0]
