"""Business metric calculations.

All metrics are computed from simulation state in Python; the LLM never
produces metrics. Ratios return ``0.0`` when their denominator is zero.
"""

from __future__ import annotations

from .state import SimulationState


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def customer_fulfillment_rate(state: SimulationState) -> float:
    """``fulfilled_units / total_customer_demand``."""
    return _ratio(state.total_fulfilled, state.total_demand)


def supplier_fulfillment_rate(state: SimulationState) -> float:
    """``supplier_fulfilled_units / total_requested_units``."""
    return _ratio(state.total_supplier_fulfilled, state.total_requested)


def delivery_utilization(state: SimulationState) -> float:
    """``delivered_units / total_delivery_capacity``."""
    return _ratio(state.total_delivered, state.total_delivery_capacity)


def stockout_quantity(state: SimulationState) -> int:
    """Total customer demand that could not be fulfilled."""
    return state.total_stockout


def overstock_quantity(state: SimulationState) -> int:
    """Store inventory currently above the target level."""
    return sum(
        max(0, product.store_inventory - state.target_inventory)
        for product in state.products.values()
    )


def invalid_action_rate(state: SimulationState) -> float:
    """``invalid_actions / total_agent_actions``."""
    return _ratio(state.invalid_actions, state.total_actions)


def compute_metrics(state: SimulationState) -> dict[str, float]:
    """Return all business metrics for the current state."""
    return {
        "round": state.round_no,
        "customer_fulfillment_rate": customer_fulfillment_rate(state),
        "supplier_fulfillment_rate": supplier_fulfillment_rate(state),
        "delivery_utilization": delivery_utilization(state),
        "stockout_quantity": stockout_quantity(state),
        "overstock_quantity": overstock_quantity(state),
        "invalid_action_rate": invalid_action_rate(state),
        "total_units_sold": state.total_fulfilled,
        "total_demand": state.total_demand,
    }
