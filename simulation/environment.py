"""The shared simulation environment.

The environment owns simulation state and is the *only* component that mutates
it. Agents compute decisions; the environment applies them. Its methods are
either round bookkeeping or appliers for an agent's decision.
"""

from __future__ import annotations

from .state import Event, SimulationState


class Environment:
    """Owns the simulation state and applies agent decisions to it."""

    def __init__(self, state: SimulationState) -> None:
        self.state = state

    # -- event log --------------------------------------------------------

    def record_event(self, message: str) -> None:
        self.state.events.append(Event(round_no=self.state.round_no, message=message))

    # -- round lifecycle --------------------------------------------------

    def begin_round(self) -> None:
        """Advance the round counter and reset per-round values."""
        self.state.round_no += 1
        self.state.delivery_used = 0
        self.state.total_delivery_capacity += self.state.delivery_capacity
        for product in self.state.products.values():
            product.demand = 0
            product.order_pending = 0
            product.delivered = 0
            product.fulfilled = 0
            product.unfulfilled = 0

    # -- appliers ---------------------------------------------------------

    def apply_demand(self, demand: dict[str, int]) -> None:
        """Apply the customer's generated demand."""
        for name, quantity in demand.items():
            product = self.state.products[name]
            product.demand = quantity
            self.state.total_demand += quantity
            self.record_event(f"Customer demand generated: {name} {quantity}")

    def register_request(
        self, product_name: str, quantity: int, reason: str = ""
    ) -> None:
        """Apply the Store Manager's inventory request as a pending order."""
        product = self.state.products[product_name]
        product.order_pending += quantity
        self.state.total_requested += quantity
        message = f"Store Manager requested {product_name} {quantity}"
        if reason:
            message += f" ({reason})"
        self.record_event(message)

    def apply_supplier_fulfillment(self, fulfilled: dict[str, int]) -> None:
        """Apply the supplier's decision to fulfil pending orders."""
        for name, quantity in fulfilled.items():
            product = self.state.products[name]
            rejected = product.order_pending - quantity
            product.supplier_stock -= quantity
            product.order_pending -= quantity
            product.pending_delivery += quantity
            self.state.total_supplier_fulfilled += quantity
            message = f"Supplier fulfilled {name} {quantity}"
            if rejected:
                message += f" (rejected {rejected} unavailable)"
            self.record_event(message)

    def apply_delivery(self, delivered: dict[str, int]) -> None:
        """Apply the logistics decision to move stock to the store."""
        for name, quantity in delivered.items():
            product = self.state.products[name]
            product.pending_delivery -= quantity
            product.store_inventory += quantity
            product.delivered += quantity
            self.state.delivery_used += quantity
            self.state.total_delivered += quantity
            self.record_event(f"Logistics delivered {name} {quantity}")

    def fulfill_demand(self) -> None:
        """Serve customer demand from store inventory (no decision involved)."""
        for name, product in self.state.products.items():
            fulfilled = min(product.store_inventory, product.demand)
            unfulfilled = product.demand - fulfilled
            product.store_inventory -= fulfilled
            product.fulfilled = fulfilled
            product.unfulfilled = unfulfilled
            self.state.total_fulfilled += fulfilled
            self.state.total_stockout += unfulfilled
            if unfulfilled > 0:
                self.record_event(
                    f"{unfulfilled} units of {name} demand remain unfulfilled"
                )
