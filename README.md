# DAB: Decision Architecture for Businesses

A terminal-based multi-agent retail-operations simulation. An LLM-powered
**Store Manager** makes inventory decisions while deterministic **Supplier**,
**Customer**, and **Logistics** agents execute operational responsibilities.
The simulation measures whether AI-driven decisions improve measurable
business outcomes versus rule-based baselines.

> Status: **Milestone 6 — demo ready**. One command launches the dashboard,
> the LLM Store Manager is verified live against Groq, the deterministic
> fallback is proven, and five scenarios can be compared headlessly.
>
> Demo walkthrough: see [DEMO.md](DEMO.md).

## Requirements

- Python 3.11+ (developed against 3.14)

Coding style for this repo: see [GUIDELINES.md](GUIDELINES.md) (ponytail mode — smallest complete change).

## Setup

```bash
# create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell
# source .venv/bin/activate   # macOS / Linux

# install dependencies
pip install -r requirements.txt

# create your local environment file
copy .env.example .env        # Windows
# cp .env.example .env        # macOS / Linux
```

Then edit `.env` and set `LLM_MODEL` and `LLM_API_KEY` for your provider
(default provider: Groq, OpenAI-compatible API).

## Commands

Launch the dashboard (the demo command):

```bash
python main.py
```

`python main.py --config` prints the configuration and exits — useful as a
quick credential check.

Run the tests:

```bash
python -m pytest
```

Run the standalone simulation core (no LLM, 10 rounds):

```bash
python -m simulation.scheduler
```

The dashboard can also be started directly:

```bash
python -m tui
```

Commands: `n` next round, `r` run all, `reset`, `s <name>` change scenario, `q` quit.

Run the evaluation framework (headless, no TUI):

```bash
python -m evaluation
```

Add `--llm` to include the live LLM Store Manager (uses API credits):

```bash
python -m evaluation --seeds 1 --rounds 5 --llm
```

## Configuration

All secrets and environment-specific values are read from environment
variables (optionally via a local `.env`). See `.env.example`.

| Variable           | Purpose                                  |
| :----------------- | :--------------------------------------- |
| `LLM_PROVIDER`     | Provider name (`groq` default, or `openrouter`) |
| `LLM_MODEL`        | Verified model ID                        |
| `LLM_API_KEY`      | API key (never committed)                |
| `LLM_BASE_URL`     | OpenAI-compatible base URL (defaults to Groq) |
| `LLM_TIMEOUT`      | Request timeout in seconds               |
| `LLM_MAX_RETRIES`  | Retry attempts on failure                |
| `SIMULATION_SEED`  | RNG seed for reproducible runs           |
| `SIMULATION_ROUNDS`| Default number of rounds                 |

## Project structure

```
config.py            # environment-driven configuration
main.py              # application entry point
simulation/          # state, environment, scheduler, executor, metrics
agents/              # base interface + the four agents
llm/                 # provider client, prompts, schemas, validation
tui/                 # Rich terminal dashboard
evaluation/          # scenario runner, baselines, comparison report
tests/               # pytest suite
results/             # generated evaluation output
```

## Roadmap

- [x] Milestone 0 — repository and environment
- [x] Milestone 1 — simulation core
- [x] Milestone 2 — agent system
- [x] Milestone 3 — LLM integration
- [x] Milestone 4 — TUI
- [x] Milestone 5 — evaluation engine
- [x] Milestone 6 — demo readiness
