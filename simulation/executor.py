"""Action validation and execution.

Agents (including the LLM Store Manager) return an :class:`Action`. The
executor validates it, then applies it through the environment. Structural
validation only lives here; business-level rejection (e.g. the supplier not
having enough stock) is handled by the environment.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Collection

from .environment import Environment
from .state import SimulationState

# Actions the Store Manager is allowed to request in the MVP.
ALLOWED_ACTIONS = frozenset({"request_inventory", "wait"})


@dataclass
class Action:
    """A structured action returned by an agent."""

    action: str
    target: str | None = None
    quantity: int = 0
    reason: str = ""


@dataclass
class ProductObservation:
    """The subset of a product's state an agent is allowed to observe."""

    name: str
    store_inventory: int
    supplier_stock: int
    pending_delivery: int
    demand: int


@dataclass
class Observation:
    """The subset of simulation state handed to the Store Manager."""

    round_no: int
    products: list[ProductObservation] = field(default_factory=list)
    delivery_capacity: int = 0
    delivery_used: int = 0

    def by_name(self, name: str) -> ProductObservation:
        for product in self.products:
            if product.name == name:
                return product
        raise KeyError(name)


def build_observation(state: SimulationState) -> Observation:
    """Build the Store Manager's observation from the current state."""
    products = [
        ProductObservation(
            name=product.name,
            store_inventory=product.store_inventory,
            supplier_stock=product.supplier_stock,
            pending_delivery=product.pending_delivery,
            demand=product.demand,
        )
        for product in state.products.values()
    ]
    return Observation(
        round_no=state.round_no,
        products=products,
        delivery_capacity=state.delivery_capacity,
        delivery_used=state.delivery_used,
    )


def validate_action(product_names: Collection[str], action: Action) -> tuple[bool, str]:
    """Check an action is structurally valid. Returns ``(ok, reason)``.

    Takes product names rather than the whole state so an agent can validate a
    decision against its own observation.
    """
    if action.action not in ALLOWED_ACTIONS:
        return False, f"unknown action {action.action!r}"

    if action.action == "wait":
        return True, ""

    # request_inventory
    if action.target not in product_names:
        return False, f"unknown product {action.target!r}"
    if not isinstance(action.quantity, int) or isinstance(action.quantity, bool):
        return False, "quantity must be an integer"
    if action.quantity <= 0:
        return False, "quantity must be positive"
    return True, ""


def execute_action(environment: Environment, action: Action) -> bool:
    """Validate then apply an action. Returns ``True`` if it was executed.

    Every attempted action counts toward ``total_actions``; rejected ones also
    count toward ``invalid_actions`` and are logged.
    """
    state = environment.state
    state.total_actions += 1

    ok, reason = validate_action(state.products, action)
    if not ok:
        state.invalid_actions += 1
        environment.record_event(f"Invalid action rejected: {reason}")
        return False

    if action.action == "wait":
        reason = f" ({action.reason})" if action.reason else ""
        environment.record_event(f"Store Manager chose to wait{reason}")
    elif action.action == "request_inventory":
        environment.register_request(action.target, action.quantity, action.reason)
    return True
