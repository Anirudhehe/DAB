"""Comparison report and persistence for evaluation results.

Produces the PRD section 10 comparison table and writes per-seed results to
JSON and CSV. The LLM is never declared better unless the numbers say so.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from evaluation.runner import AGGREGATED_METRICS, ScenarioResult

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"

# Columns of the comparison table, mapped to how each value is shown.
TABLE_HEADERS = ("Agent", "Fulfillment", "Stockout", "Overstock", "Invalid Actions")


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def comparison_rows(results: list[ScenarioResult], scenario: str) -> list[dict[str, str]]:
    """One table row per agent for a single scenario."""
    rows: list[dict[str, str]] = []
    for result in results:
        if result.scenario != scenario:
            continue
        rows.append(
            {
                "Agent": result.agent,
                "Fulfillment": _percent(result.metrics["customer_fulfillment_rate"]),
                "Stockout": f"{result.metrics['stockout_quantity']:.1f}",
                "Overstock": f"{result.metrics['overstock_quantity']:.1f}",
                "Invalid Actions": _percent(result.metrics["invalid_action_rate"]),
            }
        )
    return rows


def render_table(results: list[ScenarioResult], scenario: str) -> str:
    """Plain-text comparison table (no Rich, so it works headless)."""
    rows = comparison_rows(results, scenario)
    widths = [len(header) for header in TABLE_HEADERS]
    for row in rows:
        for i, header in enumerate(TABLE_HEADERS):
            widths[i] = max(widths[i], len(row[header]))

    def line(values: tuple[str, ...]) -> str:
        return " | ".join(value.ljust(widths[i]) for i, value in enumerate(values))

    header_line = line(TABLE_HEADERS)
    separator = "-+-".join("-" * width for width in widths)
    body = [line(tuple(row[header] for header in TABLE_HEADERS)) for row in rows]
    return "\n".join([f"Scenario: {scenario}", header_line, separator, *body])


def winner(results: list[ScenarioResult], scenario: str, metric: str) -> str | None:
    """Name of the best agent for a metric, or ``None`` on a tie."""
    scored = [
        (result.agent, result.metrics.get(metric, 0.0))
        for result in results
        if result.scenario == scenario
    ]
    if not scored:
        return None
    ranked = sorted(scored, key=lambda item: item[1], reverse=True)
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return None
    return ranked[0][0]


def to_records(results: list[ScenarioResult]) -> list[dict]:
    """Flatten results (one record per seed) for serialisation."""
    records: list[dict] = []
    for result in results:
        for seed, metrics in zip(result.seeds, result.per_seed):
            record = {
                "scenario": result.scenario,
                "agent": result.agent,
                "seed": seed,
                "rounds": result.rounds,
            }
            record.update({key: metrics.get(key, 0.0) for key in AGGREGATED_METRICS})
            records.append(record)
    return records


def save_results(
    results: list[ScenarioResult], results_dir: Path | None = None
) -> tuple[Path, Path]:
    """Write per-seed records to CSV and the full summary to JSON."""
    directory = results_dir or RESULTS_DIR
    directory.mkdir(parents=True, exist_ok=True)

    csv_path = directory / "evaluation.csv"
    fieldnames = ["scenario", "agent", "seed", "rounds", *AGGREGATED_METRICS]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(to_records(results))

    json_path = directory / "evaluation.json"
    payload = {
        "results": [
            {
                "scenario": result.scenario,
                "agent": result.agent,
                "seeds": result.seeds,
                "rounds": result.rounds,
                "metrics": result.metrics,
                "per_seed": result.per_seed,
                "llm": asdict(result.llm) if result.llm else None,
            }
            for result in results
        ]
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return csv_path, json_path
