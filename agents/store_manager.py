"""Store Manager agents.

``StoreManagerAgent`` is the deterministic baseline. ``LLMStoreManagerAgent``
uses an LLM for the same decision and falls back to the baseline whenever the
model call fails or returns something unusable, so a round always completes.
"""

from __future__ import annotations

from dataclasses import dataclass

from agents.base_agent import Agent
from llm.model_client import LLMError, ModelClient
from llm.prompts import build_messages
from llm.validator import ActionParseError, parse_action
from simulation.executor import Action, Observation, build_observation, validate_action
from simulation.state import SimulationState


class StoreManagerAgent(Agent):
    """Orders the product with the largest uncovered demand."""

    name = "store_manager"

    def observe(self, state: SimulationState) -> Observation:
        return build_observation(state)

    def decide(self, observation: Observation) -> Action:
        best: str | None = None
        best_deficit = 0
        for product in observation.products:
            covered = product.store_inventory + product.pending_delivery
            deficit = product.demand - covered
            if deficit > best_deficit:
                best_deficit = deficit
                best = product.name

        if best is None:
            return Action(action="wait", reason="Demand already covered")
        return Action(
            action="request_inventory",
            target=best,
            quantity=best_deficit,
            reason="Ordering to cover expected demand",
        )


@dataclass
class LLMStats:
    """LLM reliability counters (PRD section 11)."""

    requests: int = 0
    valid: int = 0
    parse_failures: int = 0
    api_errors: int = 0
    fallbacks: int = 0
    latency_ms_total: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def valid_rate(self) -> float:
        """Share of requests that produced a usable action."""
        return self.valid / self.requests if self.requests else 0.0

    @property
    def mean_latency_ms(self) -> float:
        return self.latency_ms_total / self.requests if self.requests else 0.0


class LLMStoreManagerAgent(Agent):
    """Store Manager whose decision comes from an LLM, with a safe fallback."""

    name = "llm_store_manager"

    def __init__(self, client: ModelClient, fallback: Agent | None = None) -> None:
        self._client = client
        self._fallback = fallback or StoreManagerAgent()
        self.stats = LLMStats()

    def observe(self, state: SimulationState) -> Observation:
        return build_observation(state)

    def decide(self, observation: Observation) -> Action:
        self.stats.requests += 1
        try:
            text = self._client.complete(build_messages(observation))
            action = parse_action(text)
            product_names = [product.name for product in observation.products]
            ok, reason = validate_action(product_names, action)
            if not ok:
                raise ActionParseError(reason)
        except LLMError as exc:
            self.stats.api_errors += 1
            return self._fallback_decision(observation, f"LLM call failed: {exc}")
        except ActionParseError as exc:
            self.stats.parse_failures += 1
            return self._fallback_decision(observation, f"unusable LLM response: {exc}")

        self.stats.valid += 1
        self.stats.latency_ms_total += self._client.last_latency_ms
        self.stats.prompt_tokens += self._client.last_prompt_tokens
        self.stats.completion_tokens += self._client.last_completion_tokens
        return action

    def _fallback_decision(self, observation: Observation, why: str) -> Action:
        self.stats.fallbacks += 1
        action = self._fallback.decide(observation)
        action.reason = f"{why}; used deterministic fallback"
        return action
