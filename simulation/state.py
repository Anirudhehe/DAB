"""Simulation state.

These objects hold the authoritative data for a running simulation. They are
mutated only by the :class:`~simulation.environment.Environment`; agents and
the executor never touch them directly.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Product:
    """A single product tracked by the simulation."""

    name: str
    # Persistent quantities (carried across rounds).
    store_inventory: int = 0
    supplier_stock: int = 0
    pending_delivery: int = 0
    # Per-round quantities (reset at the start of every round).
    demand: int = 0
    order_pending: int = 0
    delivered: int = 0
    fulfilled: int = 0
    unfulfilled: int = 0


@dataclass
class Event:
    """A single entry in the simulation event log."""

    round_no: int
    message: str


@dataclass
class SimulationState:
    """The complete state of one simulation run."""

    products: dict[str, Product] = field(default_factory=dict)
    round_no: int = 0
    rounds_total: int = 0

    # Delivery capacity is a per-round budget; ``delivery_used`` resets each round.
    delivery_capacity: int = 0
    delivery_used: int = 0

    # Inventory level above which stock counts as overstock (used by metrics).
    target_inventory: int = 0

    events: list[Event] = field(default_factory=list)

    # Cumulative counters tracked across the whole run (see PRD section 8).
    total_demand: int = 0
    total_fulfilled: int = 0
    total_requested: int = 0
    total_supplier_fulfilled: int = 0
    total_delivered: int = 0
    total_delivery_capacity: int = 0
    total_stockout: int = 0
    total_actions: int = 0
    invalid_actions: int = 0

    @property
    def product_names(self) -> list[str]:
        return list(self.products.keys())

    def product(self, name: str) -> Product:
        return self.products[name]
