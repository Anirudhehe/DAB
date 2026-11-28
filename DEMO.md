# DAB demo script

A short, repeatable walkthrough for the DAB (Decision Architecture for
Businesses) sandbox. Total run time is a few minutes.

## 0. Setup (once)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # then put a real key in LLM_API_KEY
```

Confirm credentials and model before demoing:

```powershell
.\.venv\Scripts\python.exe main.py --config
```

`API key set : yes` means the LLM Store Manager will be used. If it says `no`,
the demo still works — the deterministic Store Manager runs instead.

## 1. Launch (one command)

```powershell
.\.venv\Scripts\python.exe main.py
```

Opens the Rich dashboard. Controls:

| Key | Action |
| :-- | :----- |
| `n` | run the next round |
| `r` | run all remaining rounds |
| `reset` | restart the run |
| `s <name>` | switch scenario (`normal_demand`, `supplier_shortage`, `delivery_bottleneck`, `demand_spike`, `low_demand`) |
| `q` | quit |

## 2. Live walkthrough

1. **Header** — note the scenario, round counter, seed, and the agent name
   (`llm_store_manager` when a key is configured, otherwise `store_manager`).
2. Press `n` once. Point at the **Agents** table: each role's objective,
   its action this round, and its status (`nominal` / `stockout` / `short` /
   `backlog`).
3. Point at the **Products** table — unmet demand is highlighted red.
4. Show the **Metrics** panel (fulfillment, stockout, delivery utilisation,
   invalid actions) and the **Warnings** panel (bottlenecks in plain language).
5. Press `r` to run the rest of the run, then `reset`.

## 3. The three headline scenarios

Run each with `s <name>` then `r`:

- **normal_demand** — the baseline case.
- **supplier_shortage** — supplier stock is scarce; watch the Supplier status
  turn `short` and requests get rejected.
- **delivery_bottleneck** — capacity is 3 units/round; watch the Logistics
  status turn `backlog` while the store waits.

Talking point: every number on screen is computed in Python from simulation
state. The model only chooses the Store Manager's action; it never touches
state or metrics directly.

## 4. LLM vs rule-based baselines

Headless comparison, no TUI needed:

```powershell
# baselines only, 5 seeds (fast, no API cost)
.\.venv\Scripts\python.exe -m evaluation

# include the live LLM Store Manager on a small budget
.\.venv\Scripts\python.exe -m evaluation --llm --seeds 1 --rounds 5 `
    --scenarios normal_demand supplier_shortage delivery_bottleneck
```

Results are written to `results/evaluation.json` and `results/evaluation.csv`.

Honest talking point: the LLM is **not** automatically better. On the demo run
the LLM led on `supplier_shortage` (27.8% vs 22.7% / 18.6%) and tied elsewhere.
Report what the numbers say — do not overclaim.

## 5. Prove the fallback works

Force the model call to fail and show the simulation still completes:

```powershell
.\.venv\Scripts\python.exe -c "from dataclasses import replace; from config import load_config; from agents.store_manager import LLMStoreManagerAgent; from llm.model_client import ModelClient; from simulation.scheduler import SimulationRunner; from simulation.scenarios import get_scenario; cfg = replace(load_config().llm, model='no-such-model-xyz', max_retries=0); a = LLMStoreManagerAgent(ModelClient(cfg)); r = SimulationRunner(get_scenario('normal_demand'), store_manager=a, seed=1, rounds=2); r.run(); print('rounds:', r.state.round_no); print('stats:', a.stats)"
```

Expected: `rounds: 2` and `LLMStats(requests=2, ..., api_errors=2, fallbacks=2, ...)`.
The run finishes on the deterministic fallback with no crash and no invalid
actions.

## 6. Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Live model tests are included but skip automatically when no key is present:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_llm_live.py -q -s
```

## Troubleshooting

| Symptom | Cause / fix |
| :------ | :---------- |
| `API key set : no` | `.env` missing or `LLM_API_KEY` empty by design. |
| HTTP 401 on a live call | Key is a Groq key but `LLM_BASE_URL` points at another provider. Use `https://api.groq.com/openai/v1`. |
| Dashboard exits immediately | You piped input; run it in a real interactive terminal. |
| Low fulfillment everywhere | Expected with one action per round and limited delivery capacity — it is a simulation property, not an error. |
