"""Interactive terminal UI for DAB.

Wires :class:`~simulation.scheduler.SimulationRunner` to the pure Rich panels
in :mod:`tui.panels`. This module contains no simulation mechanics: every
number shown comes from the run state or the computed metrics.
"""

from __future__ import annotations

from collections.abc import Callable

from rich.console import Console

from agents.base_agent import Agent
from agents.store_manager import LLMStoreManagerAgent, StoreManagerAgent
from config import load_config
from llm.model_client import ModelClient
from simulation.metrics import compute_metrics
from simulation.scenarios import SCENARIOS, get_scenario
from simulation.scheduler import SimulationRunner

from .panels import render_frame

PROMPT = "(n)ext  (r)un all  (reset)  (s)cene <name>  (q)uit > "


def build_store_manager() -> Agent:
    """Use the LLM Store Manager when configured, else the deterministic one."""
    config = load_config()
    if not config.llm.is_configured:
        return StoreManagerAgent()
    return LLMStoreManagerAgent(ModelClient(config.llm), fallback=StoreManagerAgent())


class SimulationApp:
    """Owns one :class:`SimulationRunner` and drives it from the keyboard."""

    def __init__(
        self,
        scenario_name: str = "normal_demand",
        seed: int | None = None,
        rounds: int | None = None,
        store_manager: Agent | None = None,
        console: Console | None = None,
    ) -> None:
        config = load_config()
        self.console = console or Console()
        self.seed = config.simulation.seed if seed is None else seed
        self.rounds = config.simulation.rounds if rounds is None else rounds
        self.store_manager = store_manager or build_store_manager()
        self.status = "idle"
        self.reset(scenario_name)

    # -- lifecycle --------------------------------------------------------

    def reset(self, scenario_name: str | None = None) -> None:
        """Rebuild the runner from scratch (optionally switching scenario)."""
        if scenario_name is not None:
            self.scenario_name = scenario_name
        scenario = get_scenario(self.scenario_name)
        self.runner = SimulationRunner(
            scenario,
            store_manager=self.store_manager,
            seed=self.seed,
            rounds=self.rounds,
        )
        self.status = "idle"

    # -- read-only views --------------------------------------------------

    @property
    def state(self):
        return self.runner.state

    @property
    def metrics(self) -> dict[str, float]:
        return self.runner.last_metrics or compute_metrics(self.runner.state)

    @property
    def finished(self) -> bool:
        return self.state.round_no >= self.rounds

    def frame(self):
        return render_frame(
            self.state,
            self.metrics,
            self.rounds,
            scenario_name=self.scenario_name,
            agent_name=self.store_manager.name,
            status=self.status,
            seed=self.seed,
        )

    def render(self) -> None:
        self.console.clear()
        self.console.print(self.frame())

    # -- commands ---------------------------------------------------------

    def next_round(self) -> bool:
        """Run one round. Returns False once the run is already complete."""
        if self.finished:
            self.status = "complete"
            return False
        self.runner.run_round()
        self.status = "complete" if self.finished else "running"
        return True

    def run_all(self) -> None:
        while self.next_round():
            pass
        self.status = "complete"

    def change_scenario(self, name: str) -> None:
        get_scenario(name)  # raises KeyError with the list of known scenarios
        self.reset(name)

    # -- interactive loop -------------------------------------------------

    def run(self, read_command: Callable[[str], str] | None = None) -> None:
        read = read_command or input
        self.render()
        while True:
            try:
                raw = read(PROMPT)
            except (EOFError, KeyboardInterrupt):
                self.console.print("\nbye")
                return

            try:
                if not self._dispatch((raw or "").strip()):
                    return
            except Exception as exc:  # keep the UI alive on any failure
                self.console.print(f"[bold red]error:[/] {exc}")
            self.render()

    def _dispatch(self, command: str) -> bool:
        """Handle one command. Returns False to quit."""
        name, _, argument = command.partition(" ")
        name = name.lower()
        argument = argument.strip()

        if name in ("", "n", "next"):
            self.next_round()
        elif name in ("r", "run"):
            self.run_all()
        elif name in ("reset",):
            self.reset()
        elif name in ("s", "scene", "scenario"):
            if not argument:
                known = ", ".join(sorted(SCENARIOS))
                self.console.print(f"[yellow]known scenarios:[/] {known}")
            else:
                self.change_scenario(argument)
        elif name in ("q", "quit", "exit"):
            self.console.print("[dim]bye[/]")
            return False
        else:
            self.console.print(f"[yellow]unknown command:[/] {command!r}")
        return True


def main() -> int:
    SimulationApp().run()
    return 0


if __name__ == "__main__":  # pragma: no cover - manual entry point
    raise SystemExit(main())
