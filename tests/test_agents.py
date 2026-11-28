"""Milestone 2 tests: agent interface, scoped observations, no state mutation."""

from __future__ import annotations

import random

from agents.customer import CustomerAgent
from agents.logistics import LogisticsAgent
from agents.store_manager import StoreManagerAgent
from agents.supplier import SupplierAgent
from simulation.executor import Action, Observation
from simulation.scenarios import build_initial_state, get_scenario


def fresh_state():
    return build_initial_state(get_scenario("normal_demand"), 10)


def snapshot(state) -> dict:
    return {
        name: (
            p.store_inventory,
            p.supplier_stock,
            p.pending_delivery,
            p.demand,
            p.fulfilled,
        )
        for name, p in state.products.items()
    }


# -- Store Manager --------------------------------------------------------


def test_store_manager_observes_only_a_scoped_view():
    observation = StoreManagerAgent().observe(fresh_state())
    assert isinstance(observation, Observation)
    assert not hasattr(observation, "events")
    assert not hasattr(observation, "total_demand")


def test_store_manager_orders_the_largest_deficit():
    state = fresh_state()
    state.product("rice").store_inventory = 2
    state.product("rice").demand = 8  # deficit 6
    state.product("flour").demand = 1  # already covered

    action = StoreManagerAgent().decide(StoreManagerAgent().observe(state))
    assert action == Action(
        action="request_inventory",
        target="rice",
        quantity=6,
        reason="Ordering to cover expected demand",
    )


def test_store_manager_waits_when_demand_is_covered():
    state = fresh_state()
    for product in state.products.values():
        product.demand = 0
    action = StoreManagerAgent().decide(StoreManagerAgent().observe(state))
    assert action.action == "wait"


# -- Supplier -------------------------------------------------------------


def test_supplier_fulfils_up_to_available_stock():
    state = fresh_state()
    state.product("rice").order_pending = 5
    state.product("rice").supplier_stock = 3
    state.product("flour").order_pending = 0

    agent = SupplierAgent()
    assert agent.decide(agent.observe(state)) == {"rice": 3}


# -- Logistics ------------------------------------------------------------


def test_logistics_respects_delivery_capacity():
    state = fresh_state()
    state.delivery_capacity = 4
    state.product("rice").pending_delivery = 10
    state.product("flour").pending_delivery = 5

    agent = LogisticsAgent()
    assert agent.decide(agent.observe(state)) == {"rice": 4}


def test_logistics_delivers_nothing_without_capacity():
    state = fresh_state()
    state.delivery_capacity = 0
    state.product("rice").pending_delivery = 10

    agent = LogisticsAgent()
    assert agent.decide(agent.observe(state)) == {}


# -- Customer -------------------------------------------------------------


def test_customer_is_deterministic_for_a_seed():
    scenario = get_scenario("normal_demand")
    first = CustomerAgent(scenario.demand_base, scenario.demand_variance, random.Random(7))
    second = CustomerAgent(scenario.demand_base, scenario.demand_variance, random.Random(7))

    state = fresh_state()
    assert first.decide(first.observe(state)) == second.decide(second.observe(state))


def test_customer_demand_is_never_negative():
    scenario = get_scenario("normal_demand")
    agent = CustomerAgent(scenario.demand_base, scenario.demand_variance, random.Random(0))
    state = fresh_state()
    assert all(value >= 0 for value in agent.decide(agent.observe(state)).values())


# -- acceptance: agents cannot mutate state ------------------------------


def test_agents_do_not_mutate_state():
    scenario = get_scenario("normal_demand")
    state = fresh_state()
    before = snapshot(state)

    for agent in (StoreManagerAgent(), SupplierAgent(), LogisticsAgent()):
        agent.decide(agent.observe(state))

    customer = CustomerAgent(scenario.demand_base, scenario.demand_variance, random.Random(3))
    customer.decide(customer.observe(state))

    assert snapshot(state) == before
