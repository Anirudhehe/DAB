"""Central configuration for DAB.

All secrets and environment-specific values are read from environment
variables (optionally via a local `.env` file). Nothing provider-specific
is hardcoded elsewhere in the codebase.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Load a local .env if present. Real environment variables always win.
load_dotenv(override=False)

# Default provider endpoint (any OpenAI-compatible chat-completions server works).
DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class LLMConfig:
    """Configuration for the OpenAI-compatible LLM provider."""

    provider: str
    model: str
    api_key: str
    base_url: str
    timeout: int
    max_retries: int

    @property
    def is_configured(self) -> bool:
        """True when a real API key and model are present."""
        return bool(self.api_key) and bool(self.model) and not self.api_key.startswith("your-")


@dataclass(frozen=True)
class SimulationConfig:
    """Configuration for the deterministic simulation core."""

    seed: int
    rounds: int


@dataclass(frozen=True)
class Config:
    llm: LLMConfig
    simulation: SimulationConfig


def load_config() -> Config:
    """Build a Config from the current environment."""
    llm = LLMConfig(
        provider=os.getenv("LLM_PROVIDER", "groq"),
        model=os.getenv("LLM_MODEL", ""),
        api_key=os.getenv("LLM_API_KEY", ""),
        # Groq by default; point LLM_BASE_URL at any OpenAI-compatible provider.
        base_url=os.getenv("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
        timeout=_get_int("LLM_TIMEOUT", 30),
        max_retries=_get_int("LLM_MAX_RETRIES", 2),
    )
    simulation = SimulationConfig(
        seed=_get_int("SIMULATION_SEED", 42),
        rounds=_get_int("SIMULATION_ROUNDS", 10),
    )
    return Config(llm=llm, simulation=simulation)
