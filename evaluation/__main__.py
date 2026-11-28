"""CLI: ``python -m evaluation`` runs the baselines headlessly.

The live LLM candidate is opt-in (``--llm``) and uses a small request budget,
per the PRD's guidance to avoid unnecessary API usage.
"""

from __future__ import annotations

import argparse

from agents.store_manager import LLMStoreManagerAgent, StoreManagerAgent
from config import load_config
from evaluation.baselines import ConservativeAgent, DemandAwareAgent
from evaluation.report import render_table, save_results, winner
from evaluation.runner import AGENT_FACTORY, evaluate_all
from llm.model_client import ModelClient
from simulation.scenarios import SCENARIOS


def build_agent_factories(include_llm: bool) -> dict[str, AGENT_FACTORY]:
    """The strategies to compare. The LLM entry is only added when enabled."""
    factories: dict[str, AGENT_FACTORY] = {
        "conservative": ConservativeAgent,
        "demand_aware": DemandAwareAgent,
    }
    if not include_llm:
        return factories

    config = load_config()
    if not config.llm.is_configured:
        raise SystemExit("--llm requested but LLM_API_KEY/LLM_MODEL are not configured")

    def make_llm() -> LLMStoreManagerAgent:
        return LLMStoreManagerAgent(
            ModelClient(config.llm), fallback=StoreManagerAgent()
        )

    factories["llm"] = make_llm
    return factories


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="DAB evaluation runner")
    parser.add_argument("--seeds", type=int, default=5, help="number of seeds")
    parser.add_argument("--rounds", type=int, default=10, help="rounds per run")
    parser.add_argument(
        "--scenarios", nargs="*", default=None, help="subset of scenario names"
    )
    parser.add_argument(
        "--llm", action="store_true", help="also evaluate the live LLM Store Manager"
    )
    args = parser.parse_args(argv)

    names = args.scenarios or list(SCENARIOS)
    unknown = [name for name in names if name not in SCENARIOS]
    if unknown:
        raise SystemExit(f"unknown scenario(s): {', '.join(unknown)}")

    results = evaluate_all(
        build_agent_factories(args.llm),
        seeds=list(range(args.seeds)),
        rounds=args.rounds,
        scenarios=names,
    )

    for scenario in names:
        print(render_table(results, scenario))
        best = winner(results, scenario, "customer_fulfillment_rate")
        print(f"  best fulfillment: {best or 'tie'}\n")

    csv_path, json_path = save_results(results)
    print(f"wrote {csv_path.name} and {json_path.name} to {csv_path.parent}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
