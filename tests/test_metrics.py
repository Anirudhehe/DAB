"""Milestone 1 tests: metric calculations (PRD section 11 formulas)."""

from __future__ import annotations

from simulation import metrics
from simulation.state import Product, SimulationState


def make_state(**overrides) -> SimulationState:
    state = SimulationState(
        products={
            "rice": Product(name="rice", store_inventory=5, supplier_stock=10),
            "flour": Product(name="flour", store_inventory=2, supplier_stock=0),
        },
        round_no=3,
        delivery_capacity=10,
        target_inventory=6,
    )
    for key, value in overrides.items():
        setattr(state, key, value)
    return state


def test_customer_fulfillment_rate():
    assert metrics.customer_fulfillment_rate(
        make_state(total_fulfilled=5, total_demand=10)
    ) == 0.5


def test_customer_fulfillment_rate_zero_demand_is_zero():
    assert metrics.customer_fulfillment_rate(
        make_state(total_fulfilled=0, total_demand=0)
    ) == 0.0


def test_supplier_fulfillment_rate():
    assert metrics.supplier_fulfillment_rate(
        make_state(total_supplier_fulfilled=3, total_requested=4)
    ) == 0.75


def test_supplier_fulfillment_rate_zero_requests_is_zero():
    assert metrics.supplier_fulfillment_rate(
        make_state(total_supplier_fulfilled=0, total_requested=0)
    ) == 0.0


def test_delivery_utilization():
    assert metrics.delivery_utilization(
        make_state(total_delivered=5, total_delivery_capacity=20)
    ) == 0.25


def test_delivery_utilization_zero_capacity_is_zero():
    assert metrics.delivery_utilization(
        make_state(total_delivered=0, total_delivery_capacity=0)
    ) == 0.0


def test_stockout_equals_unfulfilled_demand():
    assert metrics.stockout_quantity(make_state(total_stockout=7)) == 7


def test_overstock_counts_inventory_above_target():
    # rice 5 (<6 → 0) + flour 2 (<6 → 0) = 0
    assert metrics.overstock_quantity(make_state()) == 0

    state = make_state()
    state.product("rice").store_inventory = 9  # 9 - 6 = 3
    state.product("flour").store_inventory = 6  # exactly target → 0
    assert metrics.overstock_quantity(state) == 3


def test_invalid_action_rate():
    assert metrics.invalid_action_rate(
        make_state(invalid_actions=2, total_actions=8)
    ) == 0.25


def test_invalid_action_rate_zero_actions_is_zero():
    assert metrics.invalid_action_rate(
        make_state(invalid_actions=0, total_actions=0)
    ) == 0.0


def test_compute_metrics_returns_all_keys():
    result = metrics.compute_metrics(make_state())
    assert set(result) >= {
        "round",
        "customer_fulfillment_rate",
        "supplier_fulfillment_rate",
        "delivery_utilization",
        "stockout_quantity",
        "overstock_quantity",
        "invalid_action_rate",
        "total_units_sold",
        "total_demand",
    }
