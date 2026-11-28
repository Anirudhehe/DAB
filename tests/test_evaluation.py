"""Milestone 5 tests: scenarios, baselines, aggregation, persistence, determinism."""

from __future__ import annotations

from evaluation.baselines import ConservativeAgent, DemandAwareAgent
from evaluation.report import comparison_rows, save_results, to_records, winner
from evaluation.runner import evaluate, evaluate_all
from simulation.scenarios import SCENARIOS

EXPECTED_SCENARIOS = {
    "normal_demand",
    "supplier_shortage",
    "delivery_bottleneck",
    "demand_spike",
    "low_demand",
}


def test_all_five_scenarios_exist():
    assert set(SCENARIOS) == EXPECTED_SCENARIOS


def test_baselines_respect_the_supplier_resource_constraint():
    # Invalid actions must stay at zero and supplier fulfilment can never
    # exceed 100%, i.e. no baseline requests stock the supplier does not hold.
    for name in EXPECTED_SCENARIOS:
        for factory in (ConservativeAgent, DemandAwareAgent):
            result = evaluate(name, factory, seeds=[0, 1], rounds=8)
            assert result.metrics["invalid_action_rate"] == 0.0, (name, result.agent)
            assert result.metrics["supplier_fulfillment_rate"] <= 1.0, (name, result.agent)


def test_deterministic_results_are_reproducible():
    first = evaluate("normal_demand", DemandAwareAgent, seeds=[3, 4], rounds=6)
    second = evaluate("normal_demand", DemandAwareAgent, seeds=[3, 4], rounds=6)
    assert first.metrics == second.metrics
    assert first.per_seed == second.per_seed


def test_evaluation_runs_headless_without_the_tui():
    results = evaluate_all(
        {"conservative": ConservativeAgent, "demand_aware": DemandAwareAgent},
        seeds=[0, 1],
        rounds=5,
        scenarios=["low_demand"],
    )
    assert {result.agent for result in results} == {"conservative", "demand_aware"}


def test_low_demand_keeps_overstock_in_check():
    result = evaluate("low_demand", DemandAwareAgent, seeds=[0, 1, 2], rounds=8)
    assert result.metrics["overstock_quantity"] <= 3.0


def test_report_table_has_one_row_per_agent():
    results = evaluate_all(
        {"conservative": ConservativeAgent, "demand_aware": DemandAwareAgent},
        seeds=[0],
        rounds=5,
        scenarios=["normal_demand"],
    )
    rows = comparison_rows(results, "normal_demand")
    assert {row["Agent"] for row in rows} == {"conservative", "demand_aware"}
    assert winner(results, "normal_demand", "customer_fulfillment_rate") in {
        None,
        "conservative",
        "demand_aware",
    }


def test_results_are_saved_as_json_and_csv(tmp_path):
    results = evaluate_all(
        {"demand_aware": DemandAwareAgent},
        seeds=[0, 1],
        rounds=4,
        scenarios=["normal_demand"],
    )
    csv_path, json_path = save_results(results, results_dir=tmp_path)

    assert csv_path.exists() and json_path.exists()
    assert len(to_records(results)) == 2  # one record per seed
    assert "customer_fulfillment_rate" in json_path.read_text(encoding="utf-8")
    assert "customer_fulfillment_rate" in csv_path.read_text(encoding="utf-8")
