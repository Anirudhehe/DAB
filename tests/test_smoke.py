"""Milestone 0 smoke tests: project imports and configuration load correctly."""

from __future__ import annotations

import config
import main


def test_config_loads_with_defaults(monkeypatch):
    for var in (
        "LLM_PROVIDER",
        "LLM_MODEL",
        "LLM_API_KEY",
        "LLM_BASE_URL",
        "LLM_TIMEOUT",
        "LLM_MAX_RETRIES",
        "SIMULATION_SEED",
        "SIMULATION_ROUNDS",
    ):
        monkeypatch.delenv(var, raising=False)

    cfg = config.load_config()

    assert cfg.llm.provider == "groq"
    assert cfg.llm.base_url == config.DEFAULT_BASE_URL
    assert cfg.llm.timeout == 30
    assert cfg.llm.max_retries == 2
    assert cfg.simulation.seed == 42
    assert cfg.simulation.rounds == 10
    assert cfg.llm.is_configured is False


def test_config_reads_env_overrides(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("LLM_MODEL", "some/model-id")
    monkeypatch.setenv("LLM_API_KEY", "sk-test-123")
    monkeypatch.setenv("SIMULATION_ROUNDS", "5")

    cfg = config.load_config()

    assert cfg.llm.provider == "groq"
    assert cfg.llm.model == "some/model-id"
    assert cfg.llm.is_configured is True
    assert cfg.simulation.rounds == 5


def test_main_runs_without_error():
    assert main.main(["--config"]) == 0
