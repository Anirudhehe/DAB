"""DAB entry point.

One command launches the interactive dashboard::

    python main.py

Pass ``--config`` for a configuration summary only (used by tests and for a
quick credential check).
"""

from __future__ import annotations

import argparse

from config import load_config


def print_config() -> None:
    config = load_config()
    print("DAB: Decision Architecture for Businesses")
    print("-" * 38)
    print(f"LLM provider : {config.llm.provider}")
    print(f"LLM model    : {config.llm.model or '(not set)'}")
    print(f"API key set  : {'yes' if config.llm.is_configured else 'no'}")
    print(f"Sim seed     : {config.simulation.seed}")
    print(f"Sim rounds   : {config.simulation.rounds}")
    print("-" * 38)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="DAB: Decision Architecture for Businesses"
    )
    parser.add_argument(
        "--config", action="store_true", help="print the configuration and exit"
    )
    args = parser.parse_args(argv)

    print_config()
    if args.config:
        return 0

    from tui.app import SimulationApp

    print("Starting dashboard. Commands: n next, r run all, reset, s <name>, q quit.")
    SimulationApp().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
