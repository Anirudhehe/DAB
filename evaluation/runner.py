"""Evaluation runner: run scenarios across seeds and aggregate metrics.

Runs entirely headless (no TUI). Deterministic agents with a fixed seed
produce identical results on every run, which is what the PRD requires.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from agents.base_agent import Agent
from agents.store_manager import LLMStats
from simulation.metrics import compute_metrics
from simulation.scenarios import SCENARIOS, get_scenario
from simulation.scheduler import SimulationRunner

AGENT_FACTORY = Callable[[], Agent]

# Metrics aggregated (mean) across seeds for the comparison table.
AGGREGATED_METRICS = (
    "customer_fulfillment_rate",
    "supplier_fulfillment_rate",
    "delivery_utilization",
    "stockout_quantity",
    "overstock_quantity",
    "invalid_action_rate",
    "total_units_sold",
)


@dataclass
class ScenarioResult:
    """Result of one agent on one scenario across several seeds."""

    scenario: str
    agent: str
    seeds: list[int]
    rounds: int
    metrics: dict[str, float]  # mean across seeds
    per_seed: list[dict[str, float]]
    llm: LLMStats | None = None

    @property
    def is_llm(self) -> bool:
        return self.llm is not None


def _mean(values: Iterable[float]) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def _merge_stats(target: LLMStats, other: LLMStats) -> None:
    target.requests += other.requests
    target.valid += other.valid
    target.parse_failures += other.parse_failures
    target.api_errors += other.api_errors
    target.fallbacks += other.fallbacks
    target.latency_ms_total += other.latency_ms_total
    target.prompt_tokens += other.prompt_tokens
    target.completion_tokens += other.completion_tokens


def run_once(
    scenario_name: str,
    agent_factory: AGENT_FACTORY,
    seed: int,
    rounds: int,
) -> tuple[dict[str, float], LLMStats | None]:
    """Run a single scenario/agent/seed and return its final metrics."""
    runner = SimulationRunner(
        get_scenario(scenario_name),
        store_manager=agent_factory(),
        seed=seed,
        rounds=rounds,
    )
    runner.run()
    stats = getattr(runner.store_manager, "stats", None)
    return compute_metrics(runner.state), stats if isinstance(stats, LLMStats) else None


def evaluate(
    scenario_name: str,
    agent_factory: AGENT_FACTORY,
    seeds: list[int],
    rounds: int,
) -> ScenarioResult:
    """Run one agent across every seed and aggregate the metrics."""
    per_seed: list[dict[str, float]] = []
    llm_stats: LLMStats | None = None
    for seed in seeds:
        metrics, stats = run_once(scenario_name, agent_factory, seed, rounds)
        per_seed.append(metrics)
        if stats is not None:
            if llm_stats is None:
                llm_stats = stats
            else:
                _merge_stats(llm_stats, stats)

    aggregated = {
        key: _mean(metrics.get(key, 0.0) for metrics in per_seed)
        for key in AGGREGATED_METRICS
    }
    return ScenarioResult(
        scenario=scenario_name,
        agent=agent_factory().name,
        seeds=list(seeds),
        rounds=rounds,
        metrics=aggregated,
        per_seed=per_seed,
        llm=llm_stats,
    )


def evaluate_all(
    agent_factories: dict[str, AGENT_FACTORY],
    seeds: list[int],
    rounds: int,
    scenarios: Iterable[str] | None = None,
) -> list[ScenarioResult]:
    """Evaluate every agent on every requested scenario."""
    names = list(scenarios) if scenarios is not None else list(SCENARIOS)
    results: list[ScenarioResult] = []
    for scenario_name in names:
        for factory in agent_factories.values():
            results.append(evaluate(scenario_name, factory, seeds, rounds))
    return results
