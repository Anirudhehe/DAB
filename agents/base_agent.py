"""Base agent interface.

An agent observes a scoped view of the state and returns a decision. Agents
never mutate state: the environment applies every decision, which keeps
decision-making separated from execution (PRD section 6).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from simulation.executor import Action
from simulation.state import SimulationState

# Common decision schema: a Store Manager Action, or a ``product -> quantity``
# map for the deterministic agents (demand, fulfilment, delivery).
Decision = Action | dict[str, int]


class Agent(ABC):
    """Base class for all agents."""

    name: str = "agent"

    @abstractmethod
    def observe(self, state: SimulationState) -> Any:
        """Return the subset of state this agent is allowed to observe."""

    @abstractmethod
    def decide(self, observation: Any) -> Decision:
        """Turn an observation into a decision. Must not mutate state."""
