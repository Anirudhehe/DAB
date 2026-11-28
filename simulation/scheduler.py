"""The round scheduler.

Runs the explicit round sequence from the PRD:

1. generate customer demand
2. build the Store Manager's observation
3. request a Store Manager decision
4. validate the decision
5. execute the inventory request
6. supplier processes the request
7. logistics processes delivery
8. fulfil customer demand
9. update inventory and resources
10. calculate metrics
11. record events
12. render the updated state  (handled by the TUI in a later milestone)
"""

from __future__ import annotations

import random

from agents.base_agent import Agent
from agents.customer import CustomerAgent
from agents.logistics import LogisticsAgent
from agents.store_manager import StoreManagerAgent
from agents.supplier import SupplierAgent

from .environment import Environment
from .executor import execute_action
from .metrics import compute_metrics
from .scenarios import Scenario, build_initial_state
from .state import SimulationState


class SimulationRunner:
    """Runs a scenario round by round with pluggable agents."""

    def __init__(
        self,
        scenario: Scenario,
        store_manager: Agent | None = None,
        seed: int = 42,
        rounds: int = 10,
    ) -> None:
        self.scenario = scenario
        self.rounds = rounds
        self.state: SimulationState = build_initial_state(scenario, rounds)
        self.environment = Environment(self.state)

        rng = random.Random(seed)
        self.customer: Agent = CustomerAgent(
            scenario.demand_base, scenario.demand_variance, rng
        )
        self.supplier: Agent = SupplierAgent()
        self.logistics: Agent = LogisticsAgent()
        self.store_manager: Agent = store_manager or StoreManagerAgent()

        self.metrics_history: list[dict[str, float]] = []
        self.last_metrics: dict[str, float] = {}

    def run_round(self) -> dict[str, float]:
        """Execute a single round and return the resulting metrics."""
        env = self.environment
        state = self.state

        env.begin_round()                                                   # 1
        env.apply_demand(self.customer.decide(self.customer.observe(state)))  # 1
        action = self.store_manager.decide(                                   # 2-3
            self.store_manager.observe(state)
        )
        execute_action(env, action)                                           # 4-5
        env.apply_supplier_fulfillment(                                       # 6
            self.supplier.decide(self.supplier.observe(state))
        )
        env.apply_delivery(                                                   # 7
            self.logistics.decide(self.logistics.observe(state))
        )
        env.fulfill_demand()                                                  # 8

        metrics = compute_metrics(state)                                      # 9-10
        self.last_metrics = metrics
        self.metrics_history.append(metrics)
        return metrics

    def run(self) -> SimulationState:
        """Run the full simulation and return the final state."""
        for _ in range(self.rounds):
            self.run_round()
        return self.state


if __name__ == "__main__":  # pragma: no cover - manual smoke run
    from .scenarios import get_scenario

    runner = SimulationRunner(get_scenario("normal_demand"), seed=42, rounds=10)
    runner.run()
    for event in runner.state.events:
        print(f"[R{event.round_no:02d}] {event.message}")
    print("-" * 40)
    for key, value in runner.last_metrics.items():
        print(f"{key}: {value}")
