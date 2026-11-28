"""Supplier agent (deterministic): fulfils pending orders from its own stock."""

from __future__ import annotations

from agents.base_agent import Agent
from simulation.state import SimulationState


class SupplierAgent(Agent):
    name = "supplier"

    def observe(self, state: SimulationState) -> dict[str, tuple[int, int]]:
        """Only the pending orders and stock the supplier needs."""
        return {
            product.name: (product.order_pending, product.supplier_stock)
            for product in state.products.values()
        }

    def decide(self, observation: dict[str, tuple[int, int]]) -> dict[str, int]:
        """Fulfil as much of each pending order as stock allows."""
        return {
            name: min(pending, stock)
            for name, (pending, stock) in observation.items()
            if pending > 0 and stock > 0
        }
