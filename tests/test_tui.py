"""Milestone 4 tests: the TUI renders real state and drives the simulation."""

from __future__ import annotations

import io

import pytest
from rich.console import Console

from agents.store_manager import StoreManagerAgent
from simulation.executor import Action, Observation
from tui.app import SimulationApp
from tui.panels import agent_status_table, render_frame


def render_text(renderable, width: int = 120) -> str:
    console = Console(file=io.StringIO(), width=width, no_color=True, highlight=False)
    console.print(renderable)
    return console.file.getvalue()


def make_app(store_manager=None, rounds: int = 3, scenario: str = "normal_demand"):
    return SimulationApp(
        scenario_name=scenario,
        seed=1,
        rounds=rounds,
        store_manager=store_manager or StoreManagerAgent(),
        console=Console(file=io.StringIO(), width=120, no_color=True),
    )


class BoomAgent(StoreManagerAgent):
    """Store Manager whose decision always fails, to prove the UI stays alive."""

    def decide(self, observation: Observation) -> Action:
        raise RuntimeError("boom")


# -- panels ---------------------------------------------------------------


def test_render_frame_shows_actual_state():
    app = make_app()
    app.next_round()

    text = render_text(app.frame())

    assert "DAB — Decision Architecture for Businesses" in text
    assert "scenario: normal_demand" in text
    assert "round 1/3" in text
    for product in ("rice", "flour", "oil"):
        assert product in text


def test_agent_status_table_lists_every_role():
    app = make_app()
    app.next_round()

    text = render_text(agent_status_table(app.state))

    for role in ("Customer", "Store Manager", "Supplier", "Logistics"):
        assert role in text


def test_render_frame_before_any_round_does_not_crash():
    app = make_app()
    text = render_text(render_frame(app.state, app.metrics, app.rounds))
    assert "round 0/3" in text


# -- commands -------------------------------------------------------------


def test_next_round_advances_until_complete():
    app = make_app(rounds=2)

    assert app.next_round() is True
    assert app.state.round_no == 1
    assert app.next_round() is True
    assert app.state.round_no == 2
    assert app.finished is True
    assert app.next_round() is False
    assert app.status == "complete"


def test_run_all_finishes_the_run():
    app = make_app(rounds=4)
    app.run_all()
    assert app.state.round_no == 4
    assert app.status == "complete"


def test_reset_restarts_from_round_zero():
    app = make_app(rounds=3)
    app.run_all()
    assert app.state.round_no == 3

    app.reset()

    assert app.state.round_no == 0
    assert app.state.events == []
    assert app.status == "idle"


def test_change_scenario_validates_the_name():
    app = make_app()
    with pytest.raises(KeyError, match="normal_demand"):
        app.change_scenario("no_such_scenario")

    app.change_scenario("normal_demand")
    assert app.scenario_name == "normal_demand"


# -- interactive loop -----------------------------------------------------


def test_loop_runs_commands_then_quits():
    commands = iter(["n", "r", "q"])
    app = make_app(rounds=3)

    app.run(read_command=lambda _prompt: next(commands))

    assert app.status == "complete"
    assert app.state.round_no == 3


def test_loop_survives_a_failing_decision():
    commands = iter(["n", "q"])
    app = make_app(store_manager=BoomAgent())

    app.run(read_command=lambda _prompt: next(commands))

    output = app.console.file.getvalue()
    assert "error:" in output
    assert "boom" in output


def test_loop_exits_cleanly_on_eof():
    def raise_eof(_prompt: str) -> str:
        raise EOFError

    app = make_app()
    app.run(read_command=raise_eof)

    assert "bye" in app.console.file.getvalue()


def test_unknown_command_is_reported_and_ignored():
    app = make_app()
    assert app._dispatch("wibble") is True
    assert "unknown command" in app.console.file.getvalue()
