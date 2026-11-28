"""Logistics agent (deterministic): delivers pending stock within capacity."""

from __future__ import annotations

from agents.base_agent import Agent
from simulation.state import SimulationState


class LogisticsAgent(Agent):
    name = "logistics"

    def observe(self, state: SimulationState) -> dict:
        """Only the remaining capacity and what is waiting to be delivered."""
        return {
            "capacity": state.delivery_capacity - state.delivery_used,
            "pending": {
                product.name: product.pending_delivery
                for product in state.products.values()
            },
        }

    def decide(self, observation: dict) -> dict[str, int]:
        """Deliver in product order until capacity runs out."""
        capacity = observation["capacity"]
        delivered: dict[str, int] = {}
        for name, pending in observation["pending"].items():
            if capacity <= 0:
                break
            amount = min(pending, capacity)
            if amount > 0:
                delivered[name] = amount
                capacity -= amount
        return delivered
