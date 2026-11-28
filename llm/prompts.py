"""Prompt construction for the LLM Store Manager.

The prompt carries only the agent's observation, so the model sees exactly what
the deterministic Store Manager agent sees (PRD: agents receive only the
information they are allowed to observe).
"""

from __future__ import annotations

import json

from simulation.executor import Observation

SYSTEM_PROMPT = """You are the Store Manager of a small online store.

Each round you may take exactly one action, answered as a single JSON object and
nothing else (no prose, no markdown, no code fences):

  {"action": "request_inventory", "target": "<product>", "quantity": <positive integer>, "reason": "<short explanation>"}
  {"action": "wait", "reason": "<short explanation>"}

Rules:
- "target" must be one of the product names in the observation.
- "quantity" must be a positive whole number of units.
- The supplier can only ship what it holds in stock; anything beyond that is
  rejected and wasted.
- Logistics can only move up to (delivery_capacity - delivery_used) units per
  round, so large orders arrive over several rounds.
- Unsold inventory is dead capital. Order enough to cover expected demand, not
  more.
- Use "wait" when store inventory plus pending delivery already covers demand.
"""


def observation_payload(observation: Observation) -> dict:
    """The observation as plain JSON-ready data."""
    return {
        "round": observation.round_no,
        "delivery_capacity_remaining": observation.delivery_capacity
        - observation.delivery_used,
        "products": [
            {
                "name": product.name,
                "store_inventory": product.store_inventory,
                "supplier_stock": product.supplier_stock,
                "pending_delivery": product.pending_delivery,
                "expected_demand": product.demand,
            }
            for product in observation.products
        ],
    }


def build_messages(observation: Observation) -> list[dict[str, str]]:
    """Build the chat messages for one decision."""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": "Current state:\n"
            + json.dumps(observation_payload(observation), indent=2),
        },
    ]
