"""Pydantic schema for the model's structured action response.

The model must answer with exactly this shape; anything else is a validation
failure and the caller falls back to the deterministic policy.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from simulation.executor import Action


class LLMAction(BaseModel):
    """The single JSON object the model is asked to return."""

    # Tolerate extra keys the model may add rather than failing the whole round.
    model_config = ConfigDict(extra="ignore")

    action: Literal["request_inventory", "wait"]
    target: str | None = None
    quantity: int = 0
    reason: str = ""

    def to_action(self) -> Action:
        """Convert to the core action schema used by the executor."""
        return Action(
            action=self.action,
            target=self.target,
            quantity=self.quantity,
            reason=self.reason,
        )
