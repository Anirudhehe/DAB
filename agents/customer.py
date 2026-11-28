"""Customer agent (deterministic): generates demand from a seeded RNG."""

from __future__ import annotations

import random

from agents.base_agent import Agent
from simulation.state import SimulationState


class CustomerAgent(Agent):
    name = "customer"

    def __init__(
        self,
        demand_base: dict[str, int],
        demand_variance: int,
        rng: random.Random,
    ) -> None:
        self._demand_base = demand_base
        self._demand_variance = demand_variance
        self._rng = rng

    def observe(self, state: SimulationState) -> tuple[str, ...]:
        """Demand only needs to know which products exist."""
        return tuple(state.products)

    def decide(self, observation: tuple[str, ...]) -> dict[str, int]:
        return {
            name: max(
                0,
                self._demand_base.get(name, 0)
                + self._rng.randint(-self._demand_variance, self._demand_variance),
            )
            for name in observation
        }
