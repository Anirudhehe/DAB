"""Renderable panels for the simulation TUI.

These are pure functions: they read state and metrics and return Rich
renderables. Nothing here mutates the simulation.
"""

from __future__ import annotations

from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from simulation.state import SimulationState

# Share of demand served below which the run is flagged as unhealthy.
POOR_FULFILMENT = 0.5


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def header_panel(
    state: SimulationState,
    total_rounds: int,
    scenario_name: str,
    agent_name: str,
    seed: int,
    status: str = "idle",
) -> Panel:
    title = Text("DAB — Decision Architecture for Businesses", style="bold")
    context = Text(
        f"scenario: {scenario_name}    round {state.round_no}/{total_rounds}    "
        f"agent: {agent_name}    seed: {seed}    status: {status}",
        style="dim",
    )
    return Panel(Group(title, context), border_style="cyan")


def _latest_round_messages(state: SimulationState) -> list[str]:
    """Event messages from the most recent round (empty before round 1)."""
    if not state.events:
        return []
    latest = state.events[-1].round_no
    return [event.message for event in state.events if event.round_no == latest]


def agent_status_table(state: SimulationState) -> Table:
    """What each role is doing right now, read from state and the event log."""
    table = Table(title="Agents", header_style="bold")
    for column in ("Agent", "Objective", "Current action", "Status"):
        table.add_column(column)

    messages = _latest_round_messages(state)

    def last(prefix: str) -> str:
        for message in reversed(messages):
            if message.startswith(prefix):
                return message
        return "—"

    demand = ", ".join(
        f"{product.name} {product.demand}"
        for product in state.products.values()
        if product.demand
    )
    waiting = sum(product.pending_delivery for product in state.products.values())

    rows = [
        (
            "Customer",
            "Generate demand",
            demand or "—",
            ("active", "green") if demand else ("waiting", "dim"),
        ),
        (
            "Store Manager",
            f"Keep stock ≥ {state.target_inventory}",
            last("Store Manager requested"),
            ("stockout", "red")
            if any(p.unfulfilled > 0 for p in state.products.values())
            else ("nominal", "green"),
        ),
        (
            "Supplier",
            "Fulfil store orders",
            last("Supplier fulfilled"),
            ("short", "yellow")
            if any(p.order_pending > 0 for p in state.products.values())
            else ("nominal", "green"),
        ),
        (
            "Logistics",
            "Deliver pending stock",
            last("Logistics delivered"),
            ("backlog", "yellow") if waiting > 0 else ("nominal", "green"),
        ),
    ]

    for agent, objective, action, (status, style) in rows:
        table.add_row(agent, objective, action, Text(status, style=style))
    return table


def products_table(state: SimulationState) -> Table:
    table = Table(title="Products", header_style="bold")
    table.add_column("Product")
    for column in ("Store", "Pending", "Demand", "Sold", "Unmet", "Supplier"):
        table.add_column(column, justify="right")

    for product in state.products.values():
        # Unmet demand is the thing a viewer should notice first.
        style = "bold red" if product.unfulfilled > 0 else ""
        table.add_row(
            product.name,
            str(product.store_inventory),
            str(product.pending_delivery),
            str(product.demand),
            str(product.fulfilled),
            str(product.unfulfilled),
            str(product.supplier_stock),
            style=style,
        )
    return table


def metrics_panel(metrics: dict[str, float], state: SimulationState) -> Panel:
    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold")
    table.add_column(justify="right")

    fulfilment = metrics.get("customer_fulfillment_rate", 0.0)
    rows = [
        ("Customer fulfilment", _percent(fulfilment)),
        ("Supplier fulfilment", _percent(metrics.get("supplier_fulfillment_rate", 0.0))),
        ("Delivery utilisation", _percent(metrics.get("delivery_utilization", 0.0))),
        (
            "Delivery capacity",
            f"{state.delivery_used} / {state.delivery_capacity} used",
        ),
        ("Units sold", str(metrics.get("total_units_sold", 0))),
        ("Stockout units", str(metrics.get("stockout_quantity", 0))),
        ("Overstock units", str(metrics.get("overstock_quantity", 0))),
        ("Invalid actions", f"{state.invalid_actions} / {state.total_actions}"),
    ]
    for label, value in rows:
        table.add_row(label, value)

    style = "yellow" if fulfilment < POOR_FULFILMENT and state.total_demand else "green"
    return Panel(table, title="Metrics", border_style=style)


def collect_warnings(state: SimulationState) -> list[str]:
    """Bottlenecks a viewer should be told about, in plain language."""
    messages: list[str] = []

    waiting = sum(product.pending_delivery for product in state.products.values())
    if (
        state.delivery_capacity
        and state.delivery_used >= state.delivery_capacity
        and waiting > 0
    ):
        messages.append(
            f"Delivery bottleneck: capacity {state.delivery_capacity} fully used, "
            f"{waiting} units still waiting to arrive"
        )

    for product in state.products.values():
        if product.unfulfilled > 0:
            messages.append(
                f"Stockout: {product.unfulfilled} units of {product.name} "
                f"could not be served"
            )
        if product.order_pending > 0:
            messages.append(
                f"Supplier shortfall: {product.order_pending} units of "
                f"{product.name} were rejected"
            )

    if state.invalid_actions:
        messages.append(
            f"{state.invalid_actions} invalid action(s) rejected so far "
            f"out of {state.total_actions}"
        )
    return messages


def warnings_panel(messages: list[str]) -> Panel:
    body = Group(*[Text(message, style="yellow") for message in messages])
    return Panel(body, title="Warnings", border_style="yellow")


def events_panel(state: SimulationState, limit: int = 8) -> Panel:
    recent = state.events[-limit:]
    if recent:
        body: RenderableType = Group(
            *[Text(f"[R{event.round_no:02d}] {event.message}") for event in recent]
        )
    else:
        body = Text("(no events yet — press enter to run a round)", style="dim")
    return Panel(body, title=f"Recent events ({len(recent)})", border_style="blue")


def render_frame(
    state: SimulationState,
    metrics: dict[str, float],
    total_rounds: int,
    scenario_name: str = "normal_demand",
    agent_name: str = "agent",
    status: str = "idle",
    seed: int = 0,
    event_limit: int = 8,
) -> Group:
    """The full screen for one moment in the run."""
    parts: list[RenderableType] = [
        header_panel(state, total_rounds, scenario_name, agent_name, seed, status),
        agent_status_table(state),
        products_table(state),
        metrics_panel(metrics, state),
    ]

    warnings = collect_warnings(state)
    if warnings:
        parts.append(warnings_panel(warnings))

    parts.append(events_panel(state, event_limit))
    return Group(*parts)
