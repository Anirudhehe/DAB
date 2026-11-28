"""Scenario definitions and initial-state construction.

Holds the five evaluation scenarios from the PRD: ``normal_demand``,
``supplier_shortage``, ``delivery_bottleneck``, ``demand_spike`` and
``low_demand``. This module is the single source of scenario truth; the
evaluation framework imports from here rather than duplicating definitions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .state import Product, SimulationState


@dataclass(frozen=True)
class Scenario:
    """Static configuration for one simulation scenario."""

    name: str
    products: tuple[str, ...]
    initial_store_inventory: dict[str, int] = field(default_factory=dict)
    initial_supplier_stock: dict[str, int] = field(default_factory=dict)
    demand_base: dict[str, int] = field(default_factory=dict)
    demand_variance: int = 0
    delivery_capacity: int = 0
    target_inventory: int = 0


NORMAL_DEMAND = Scenario(
    name="normal_demand",
    products=("rice", "flour", "oil"),
    initial_store_inventory={"rice": 5, "flour": 4, "oil": 3},
    initial_supplier_stock={"rice": 40, "flour": 40, "oil": 40},
    demand_base={"rice": 8, "flour": 6, "oil": 4},
    demand_variance=2,
    delivery_capacity=12,
    target_inventory=10,
)

SUPPLIER_SHORTAGE = Scenario(
    name="supplier_shortage",
    products=("rice", "flour", "oil"),
    initial_store_inventory={"rice": 5, "flour": 4, "oil": 3},
    # Supplier can only cover part of recurring demand.
    initial_supplier_stock={"rice": 6, "flour": 5, "oil": 4},
    demand_base={"rice": 8, "flour": 6, "oil": 4},
    demand_variance=2,
    delivery_capacity=12,
    target_inventory=10,
)

DELIVERY_BOTTLENECK = Scenario(
    name="delivery_bottleneck",
    products=("rice", "flour", "oil"),
    initial_store_inventory={"rice": 5, "flour": 4, "oil": 3},
    initial_supplier_stock={"rice": 40, "flour": 40, "oil": 40},
    demand_base={"rice": 8, "flour": 6, "oil": 4},
    demand_variance=2,
    # Supplier is stocked but only a trickle can reach the store each round.
    delivery_capacity=3,
    target_inventory=10,
)

DEMAND_SPIKE = Scenario(
    name="demand_spike",
    products=("rice", "flour", "oil"),
    initial_store_inventory={"rice": 5, "flour": 4, "oil": 3},
    initial_supplier_stock={"rice": 40, "flour": 40, "oil": 40},
    # Demand runs well above normal for the whole run.
    demand_base={"rice": 14, "flour": 11, "oil": 8},
    demand_variance=3,
    delivery_capacity=12,
    target_inventory=10,
)

LOW_DEMAND = Scenario(
    name="low_demand",
    products=("rice", "flour", "oil"),
    initial_store_inventory={"rice": 12, "flour": 12, "oil": 11},
    initial_supplier_stock={"rice": 40, "flour": 40, "oil": 40},
    demand_base={"rice": 2, "flour": 2, "oil": 1},
    demand_variance=1,
    delivery_capacity=12,
    target_inventory=10,
)

SCENARIOS: dict[str, Scenario] = {
    scenario.name: scenario
    for scenario in (
        NORMAL_DEMAND,
        SUPPLIER_SHORTAGE,
        DELIVERY_BOTTLENECK,
        DEMAND_SPIKE,
        LOW_DEMAND,
    )
}


def get_scenario(name: str) -> Scenario:
    """Return a scenario by name, raising a clear error if it is unknown."""
    try:
        return SCENARIOS[name]
    except KeyError:
        known = ", ".join(sorted(SCENARIOS))
        raise KeyError(f"Unknown scenario {name!r}. Known scenarios: {known}") from None


def build_initial_state(scenario: Scenario, rounds: int) -> SimulationState:
    """Create a fresh :class:`SimulationState` for the given scenario."""
    products = {
        name: Product(
            name=name,
            store_inventory=scenario.initial_store_inventory.get(name, 0),
            supplier_stock=scenario.initial_supplier_stock.get(name, 0),
        )
        for name in scenario.products
    }
    return SimulationState(
        products=products,
        round_no=0,
        rounds_total=rounds,
        delivery_capacity=scenario.delivery_capacity,
        target_inventory=scenario.target_inventory,
    )
