"""Rule-based Store Manager baselines for evaluation (PRD section 10).

Both agents see exactly the same :class:`Observation` and return the same
:class:`Action` type as the LLM Store Manager, so resource constraints are
identical across every strategy.
"""

from __future__ import annotations

from agents.base_agent import Agent
from simulation.executor import Action, Observation, build_observation
from simulation.state import SimulationState


class ConservativeAgent(Agent):
    """Baseline A: order only when stock falls below a threshold."""

    name = "conservative"

    def __init__(self, threshold: int = 5, top_up_to: int = 10) -> None:
        self._threshold = threshold
        self._top_up_to = top_up_to

    def observe(self, state: SimulationState) -> Observation:
        return build_observation(state)

    def decide(self, observation: Observation) -> Action:
        worst: str | None = None
        worst_deficit = 0
        for product in observation.products:
            if product.store_inventory >= self._threshold:
                continue
            deficit = self._top_up_to - product.store_inventory
            if deficit > worst_deficit:
                worst_deficit = deficit
                worst = product.name

        if worst is None:
            return Action(action="wait", reason="all stock above threshold")
        return self._request(observation, worst, worst_deficit)

    def _request(self, observation: Observation, name: str, quantity: int) -> Action:
        stock = observation.by_name(name).supplier_stock
        quantity = min(quantity, stock)
        if quantity <= 0:
            return Action(action="wait", reason=f"supplier has no {name} available")
        return Action(
            action="request_inventory",
            target=name,
            quantity=quantity,
            reason="below threshold",
        )


class DemandAwareAgent(Agent):
    """Baseline B: order ``max(0, expected_demand - inventory)``, clamped."""

    name = "demand_aware"

    def observe(self, state: SimulationState) -> Observation:
        return build_observation(state)

    def decide(self, observation: Observation) -> Action:
        worst: str | None = None
        worst_need = 0
        for product in observation.products:
            need = max(0, product.demand - product.store_inventory)
            if need > worst_need:
                worst_need = need
                worst = product.name

        if worst is None:
            return Action(action="wait", reason="demand already covered")

        stock = observation.by_name(worst).supplier_stock
        quantity = min(worst_need, stock)
        if quantity <= 0:
            return Action(action="wait", reason=f"supplier has no {worst} available")
        return Action(
            action="request_inventory",
            target=worst,
            quantity=quantity,
            reason="covering expected demand",
        )
