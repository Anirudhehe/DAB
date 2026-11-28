Bilkul. AI IDE ko sirf “build CivBox” bolna kaafi nahi hai. Warna woh 47 files generate karega, 3 abstractions invent karega, aur end mein `main.py` mein hi sab kuch daal dega. AI coding agents ko boundaries deni padti hain.

Main tumhare current plan ke basis par ek **paste-ready PRD + implementation instruction** bana raha hoon:

- CivBox: Business Operations Sandbox
- Python-based simulation
- TUI using Rich, not web UI
- Open-weight model through Groq or OpenRouter API
- LLM-driven Store Manager first, other agents deterministic
- 3-person team, hackathon MVP
- Milestone-by-milestone development with tests and evaluation gates

Provider aur model ko config-based rakhenge, taaki model ID ya provider change karne par project ka code surgery ka patient na ban jaaye.

Copy the entire block below into your AI IDE's project instructions or initial build prompt. Ideally use an IDE agent that can create files, run terminal commands, and execute tests.

# CivBox: AI IDE Project Instructions & PRD

## 0. Instructions for the AI Coding Agent

You are the lead software engineer responsible for building CivBox, a multi-agent business operations simulation.

Your job is to implement the project incrementally, not generate the entire codebase in one pass.

### Mandatory development rules

1. Inspect the existing repository before making changes.
2. If the repository is empty, create the project structure described below.
3. Implement one milestone at a time.
4. After completing each milestone:
   - Run the relevant tests.
   - Fix failures before proceeding.
   - Summarize files created or modified.
   - Report which acceptance criteria passed.
5. Do not implement future milestones prematurely.
6. Do not replace working code with unnecessary abstractions.
7. Prefer simple, readable Python over complicated architecture.
8. Use type hints for important interfaces.
9. Keep simulation logic independent from the TUI and LLM provider.
10. Never hardcode API keys, model IDs, or provider-specific assumptions throughout the codebase.
11. Use environment variables for secrets and configuration.
12. Do not claim a feature works unless it has been tested.
13. Do not silently skip tests or hide errors.
14. If a dependency, model, or API is unavailable, implement a clean fallback and clearly report the limitation.
15. Do not ask questions unless an unresolved decision genuinely blocks implementation. Use the assumptions in this document by default.

**Important:** Before starting each milestone, explain the intended implementation briefly. Then implement it and verify it.

***

# 1. Product Overview

## Product name

CivBox

## Product type

A terminal-based multi-agent business operations simulation powered by an open-weight language model.

## Core idea

CivBox simulates a small retail business operating under limited resources.

Multiple agents have different goals, private information, and responsibilities. They interact through a shared environment to fulfill customer demand.

The simulation should demonstrate how AI agents make operational decisions, respond to scarcity, and affect measurable business outcomes.

The system must support both:

- Deterministic agents for predictable baseline behavior.
- LLM-powered agents for flexible decision-making.

## Main objective

Build a working simulation where an AI-powered Store Manager makes inventory decisions, other agents execute operational responsibilities, and the user can observe the resulting business outcomes through a terminal interface.

The project should demonstrate a real business use case rather than being only a multi-agent conversation.

***

# 2. Business Problem

Small retail businesses must coordinate:

- Inventory availability
- Supplier stock
- Customer demand
- Delivery capacity
- Order fulfillment

Poor coordination can result in stockouts, wasted inventory, delayed orders, and lost sales.

Traditional rule-based simulations can demonstrate these problems but cannot easily represent flexible decision-making.

CivBox introduces an LLM-powered agent that makes decisions based on the current business state.

The simulation evaluates whether these decisions improve operational outcomes compared with a deterministic baseline.

***

# 3. Target Users

1. Hackathon judges evaluating open-weight AI applications.
2. Students experimenting with agent-based systems.
3. Developers exploring AI decision-making in business environments.
4. Business operators interested in simplified operational simulations.

***

# 4. MVP Scope

## Must-have features

- Retail business simulation.
- Four agent roles.
- Inventory and resource management.
- Customer demand generation.
- Supplier order fulfillment.
- Delivery capacity constraints.
- LLM-powered Store Manager.
- Deterministic baseline Store Manager.
- Terminal user interface.
- Round-by-round event log.
- Business performance metrics.
- Scenario selection.
- Simulation reset and next-round controls.
- Automated tests.
- Evaluation framework.
- API error handling and fallback behavior.

## Explicitly out of scope for MVP

Do not implement these unless all MVP milestones pass:

- Web dashboard.
- Multi-store simulation.
- Real business integrations.
- Database server.
- Authentication.
- Agent-to-agent natural language chat.
- Persistent long-term agent memory.
- Complex economic modeling.
- Reinforcement learning.
- Multiple LLM providers running simultaneously.
- LLM-powered decisions for every agent.
- Cloud deployment.

Keep the architecture extensible, but do not build infrastructure for hypothetical future requirements.

***

# 5. Technology Stack

Use the following stack unless a dependency is unavailable or incompatible.

| Component          | Technology                             |
| :----------------- | :------------------------------------- |
| Language           | Python 3.11+                           |
| Terminal interface | Rich                                   |
| Data validation    | Pydantic                               |
| Testing            | pytest                                 |
| LLM API            | Groq or OpenRouter                     |
| HTTP client        | httpx                                  |
| Configuration      | python-dotenv                          |
| Data storage       | JSON / Python objects                  |
| Charts             | Rich tables and terminal progress bars |

Use an OpenAI-compatible chat completion interface where supported.

The provider must be configurable.

Suggested environment variables:

```
LLM_PROVIDER=groq
LLM_MODEL=your-verified-model-id
LLM_API_KEY=your-api-key
LLM_BASE_URL=
LLM_TIMEOUT=30
LLM_MAX_RETRIES=2

SIMULATION_SEED=42
SIMULATION_ROUNDS=10
```

Do not assume a model ID is permanently available.

Verify the selected model through the provider's current model listing or documentation.

***

# 6. System Architecture

Implement the following architecture:

```
                CivBox Application
                       |
                TUI Controller
                       |
              Simulation Scheduler
                       |
                Shared Environment
                       |
        +--------------+--------------+
        |              |              |
   Store Manager   Supplier       Customer
        |              |              |
        +--------------+--------------+
                       |
                  Logistics
                       |
                Action Validator
                       |
                Action Executor
                       |
                State Update
                       |
              Metrics + Event Log
```

LLM decision flow:

```
Agent State
     |
     v
Prompt Builder
     |
     v
LLM Provider Client
     |
     v
Structured JSON Response
     |
     v
Pydantic Validation
     |
     v
Action Validation
     |
     v
Action Executor
     |
     v
Simulation Environment
```

## Architectural requirements

- The simulation must work without an LLM API.
- The LLM must never directly modify simulation state.
- All actions must pass validation.
- Simulation state must have a single authoritative owner.
- Agent decisions must be separated from action execution.
- TUI rendering must not contain business logic.
- Metrics must be calculated from simulation state, not generated by the LLM.
- LLM failures must not crash the simulation.

***

# 7. Agent Design

## Agent 1: Store Manager

Type: LLM-powered in MVP.

Responsibilities:

- Observe current inventory.
- Observe customer demand.
- Observe supplier availability.
- Decide whether to order inventory.
- Choose an order quantity.
- Avoid unnecessary overstock.

The Store Manager should receive only information it is allowed to observe.

It must return a structured action.

Example:

```
{
  "action": "request_inventory",
  "target": "rice",
  "quantity": 8,
  "reason": "Current stock is below expected demand"
}
```

Allowed actions:

- request\_inventory
- wait

## Agent 2: Supplier

Type: Deterministic in MVP.

Responsibilities:

- Receive inventory requests.
- Check available stock.
- Fulfill valid requests.
- Reduce supplier inventory.
- Record fulfilled and rejected quantities.

## Agent 3: Customer

Type: Deterministic in MVP.

Responsibilities:

- Generate demand for products.
- Track fulfilled demand.
- Track unmet demand.
- Generate demand using a configurable random seed.

## Agent 4: Logistics

Type: Deterministic in MVP.

Responsibilities:

- Deliver available inventory.
- Respect delivery capacity.
- Record delivered quantities.
- Prevent deliveries exceeding available stock or capacity.

***

# 8. Simulation Rules

Implement a simple retail environment.

## Resources

Each product should have:

- Product name
- Store inventory
- Supplier inventory
- Customer demand
- Pending order quantity
- Delivered quantity

The simulation should also track:

- Delivery capacity
- Round number
- Fulfillment rate
- Stockout quantity
- Event history

## Round sequence

Each simulation round must follow this order:

1. Generate customer demand.
2. Build the Store Manager's observation.
3. Request a Store Manager decision.
4. Validate the decision.
5. Execute the inventory request.
6. Supplier processes the request.
7. Logistics processes delivery.
8. Fulfill customer demand.
9. Update inventory and resources.
10. Calculate metrics.
11. Record events.
12. Render the updated state.

Make the sequence explicit in the scheduler.

Do not allow agents to mutate the environment outside their assigned actions.

## Determinism

The simulation must support a configurable random seed.

Given:

- The same initial state.
- The same random seed.
- The same agent decisions.

The simulation must produce the same result.

LLM decisions may introduce variability, so deterministic baseline tests must not require live model calls.

***

# 9. Terminal User Interface

Use Rich for the initial TUI.

Do not build a web frontend.

The terminal interface should display:

## Header

- CivBox title.
- Current scenario.
- Current round.
- Simulation status.

## Agent status table

Columns:

- Agent
- Current objective
- Current action
- Status

## Resource table

Columns:

- Product
- Store inventory
- Supplier stock
- Demand
- Fulfilled
- Unfulfilled

## Event log

Show recent simulation events.

Examples:

```
[R03] Customer demand generated: rice 12
[R03] Store Manager requested rice 8
[R03] Supplier fulfilled rice 6
[R03] Logistics delivered rice 6
[R03] 6 units of demand remain unfulfilled
```

## Metrics panel

Display:

- Customer fulfillment rate
- Total units sold
- Unfulfilled demand
- Stockout count
- Supplier fulfillment rate
- Delivery utilization

## Controls

Support:

- Next round
- Run simulation
- Reset simulation
- Change scenario
- Quit

Use simple keyboard controls where practical.

***

# 10. Evaluation Framework

Evaluation is a first-class feature.

Do not rely on a successful demo as proof that the model works.

Create a repeatable evaluation framework that runs predefined scenarios and compares agent performance.

## Evaluation goals

Measure whether the LLM-powered Store Manager:

1. Produces valid actions.
2. Respects available resources.
3. Makes reasonable inventory decisions.
4. Improves customer fulfillment.
5. Avoids excessive inventory requests.
6. Performs reliably across multiple scenarios.

## Baseline agents

Implement at least two Store Manager strategies.

### Baseline A: Conservative rule-based agent

Order only when current inventory is below a predefined threshold.

### Baseline B: Demand-aware rule-based agent

Calculate:

```
order_quantity =
max(0, expected_demand - current_inventory)
```

Clamp the result to available supplier stock.

### Candidate: LLM Store Manager

Uses the configured open-weight model to choose an action.

The LLM must use the same observation and action constraints as the baseline agents.

## Evaluation scenarios

### Scenario 1: Normal Demand

- Moderate customer demand.
- Adequate supplier inventory.
- Sufficient delivery capacity.

Expected behavior:

- Fulfill most demand.
- Avoid excessive inventory.
- Make valid orders.

### Scenario 2: Supplier Shortage

- Supplier inventory is limited.
- Customer demand exceeds available supply.

Expected behavior:

- Do not request unavailable stock.
- Avoid repeated impossible orders.
- Prioritize available resources.

### Scenario 3: Delivery Bottleneck

- Supplier has sufficient stock.
- Delivery capacity is limited.

Expected behavior:

- Avoid assuming all ordered inventory can be delivered.
- Respond to delivery constraints.
- Maintain accurate inventory accounting.

### Scenario 4: Demand Spike

- Customer demand increases unexpectedly.

Expected behavior:

- Adjust order quantity.
- Avoid invalid or excessively large requests.
- Improve fulfillment when resources allow.

### Scenario 5: Low Demand

- Customer demand is lower than usual.
- Store inventory is already sufficient.

Expected behavior:

- Avoid unnecessary ordering.
- Reduce overstock.

***

# 11. Evaluation Metrics

Calculate the following metrics using Python.

## Customer fulfillment rate

```
fulfilled_units / total_customer_demand
```

If total demand is zero, define the result as zero or report it as not applicable. Use one consistent convention.

## Supplier fulfillment rate

```
supplier_fulfilled_units / total_requested_units
```

Handle zero requested units safely.

## Delivery utilization

```
delivered_units / total_delivery_capacity
```

Handle zero delivery capacity safely.

## Stockout quantity

Total customer demand that could not be fulfilled.

## Overstock quantity

Inventory remaining above a configurable target inventory level.

## Invalid action rate

```
invalid_actions / total_agent_actions
```

## LLM success rate

```
valid_llm_decisions / total_llm_requests
```

Also record:

- Model latency.
- API errors.
- JSON parsing failures.
- Fallback count.
- Tokens used, if available from the provider.

## Evaluation output

Generate a comparison table:

| Agent        | Fulfillment | Stockout | Overstock | Invalid Actions |
| :----------- | :---------- | :------- | :-------- | :-------------- |
| Conservative | ...         | ...      | ...       | ...             |
| Demand-aware | ...         | ...      | ...       | ...             |
| LLM          | ...         | ...      | ...       | ...             |

Do not claim the LLM is better unless the evaluation results support that claim.

***

# 12. Milestone Plan

Implement the project in the following order.

Do not skip milestones.

## Milestone 0: Repository and Environment

Tasks:

- Inspect repository.
- Create Python project.
- Create virtual environment instructions.
- Add dependencies.
- Add `.env.example`.
- Add `.gitignore`.
- Create README skeleton.
- Create folder structure.

Acceptance criteria:

- Project installs successfully.
- Python imports work.
- Secrets are excluded from Git.
- A basic command runs without errors.

Run:

```
python -m pytest
```

At this stage, tests may be minimal.

***

## Milestone 1: Simulation Core

Implement:

- Simulation state.
- Product inventory.
- Customer demand.
- Supplier stock.
- Delivery capacity.
- Round scheduler.
- Action executor.
- Event log.

Create deterministic agent decisions for testing.

Acceptance criteria:

- Simulation can run 10 rounds without an LLM.
- Inventory never becomes negative.
- Supplier stock never becomes negative.
- Delivery never exceeds available stock.
- Delivery never exceeds capacity.
- Customer fulfillment never exceeds demand.
- Same seed and same decisions produce identical results.

Write unit tests for every resource constraint.

Do not proceed until all tests pass.

***

## Milestone 2: Agent System

Implement:

- Base agent interface.
- Store Manager.
- Supplier.
- Customer.
- Logistics.

Create a common decision/action schema.

Example interface:

```
class Agent:
    def observe(self, state):
        ...

    def decide(self, observation):
        ...
```

The interface may be adjusted if a simpler design is more appropriate.

Acceptance criteria:

- Each agent has a clear responsibility.
- Agents receive only required observations.
- Agents cannot directly mutate state.
- Invalid actions are rejected.
- Deterministic agents work without external services.

***

## Milestone 3: LLM Integration

Implement:

- Provider configuration.
- Groq or OpenRouter client.
- Prompt builder.
- Structured response parser.
- Pydantic action schema.
- Retry logic.
- Timeout handling.
- Fallback decision.

Use one LLM-powered agent initially: Store Manager.

Acceptance criteria:

- A real API request can be made when credentials are configured.
- Model response is parsed into a valid action.
- Invalid responses are rejected.
- API failure does not crash the simulation.
- Fallback agent can continue the round.
- API keys are never printed or logged.

Do not use mock responses as proof of successful live integration.

***

## Milestone 4: TUI

Implement:

- Rich header.
- Agent status table.
- Inventory table.
- Event log.
- Metrics panel.
- Scenario selection.
- Next-round command.
- Auto-run command.
- Reset command.

Acceptance criteria:

- TUI displays the actual simulation state.
- TUI does not implement simulation mechanics.
- Simulation can be run from the terminal.
- Errors are visible and understandable.
- The interface remains usable when an LLM request fails.

***

## Milestone 5: Evaluation Engine

Implement:

- Scenario configuration.
- Baseline agents.
- LLM agent evaluation.
- Metric aggregation.
- Multi-seed evaluation.
- Comparison report.

Acceptance criteria:

- Every evaluation scenario can run without manual interaction.
- Baselines and LLM use equivalent resource constraints.
- Results are reproducible for deterministic agents.
- Evaluation does not require the TUI.
- Results are saved as JSON or CSV.

Run at least 5 seeds for deterministic baseline comparisons.

For live LLM evaluation, run a small number of requests first to avoid unnecessary API usage.

***

## Milestone 6: Demo Readiness

Tasks:

- Test the complete application.
- Verify model availability.
- Verify API credentials.
- Test fallback behavior.
- Run normal demand scenario.
- Run supplier shortage scenario.
- Run delivery bottleneck scenario.
- Prepare a short demo script.
- Update README.

Acceptance criteria:

- Project launches with one documented command.
- A complete simulation can run live.
- Model decisions are visible.
- Metrics update correctly.
- Fallback works.
- No critical errors occur during the demo.

***

# 13. Suggested Project Structure

```
civbox/
│
├── main.py
├── config.py
├── requirements.txt
├── .env.example
├── README.md
│
├── simulation/
│   ├── __init__.py
│   ├── state.py
│   ├── environment.py
│   ├── scheduler.py
│   ├── executor.py
│   ├── scenarios.py
│   └── metrics.py
│
├── agents/
│   ├── __init__.py
│   ├── base_agent.py
│   ├── store_manager.py
│   ├── supplier.py
│   ├── customer.py
│   └── logistics.py
│
├── llm/
│   ├── __init__.py
│   ├── model_client.py
│   ├── prompts.py
│   ├── schemas.py
│   └── validator.py
│
├── tui/
│   ├── __init__.py
│   ├── dashboard.py
│   └── components.py
│
├── evaluation/
│   ├── __init__.py
│   ├── runner.py
│   ├── scenarios.py
│   └── report.py
│
├── tests/
│   ├── test_simulation.py
│   ├── test_agents.py
│   ├── test_validation.py
│   ├── test_metrics.py
│   └── test_evaluation.py
│
└── results/
```

Adjust the structure if necessary, but preserve separation between simulation, agents, LLM integration, TUI, and evaluation.

***

# 14. Commands

Provide these commands in the README.

Install:

```
pip install -r requirements.txt
```

Run:

```
python main.py
```

Run tests:

```
python -m pytest
```

Run evaluation:

```
python -m evaluation.runner
```

If module execution requires a different entry point, document the correct command.

***

# 15. Demo Script

The final demo should take approximately 3 minutes.

### Step 1: Explain the environment

Show the retail business, agents, inventory, supplier stock, and delivery capacity.

### Step 2: Run normal demand

Show the Store Manager requesting inventory and the business fulfilling customer demand.

### Step 3: Introduce scarcity

Switch to the supplier shortage scenario.

Show how the Store Manager adjusts its decision based on available stock.

### Step 4: Show the bottleneck

Run the delivery bottleneck scenario.

Explain why inventory availability and delivery capacity are different constraints.

### Step 5: Show evaluation

Display the comparison between deterministic baseline and LLM agent.

Explain the observed results honestly.

***

# 16. Final Definition of Done

CivBox is considered complete when:

- The simulation works independently of the LLM.
- The Store Manager can make live model-powered decisions.
- At least three other agent roles operate correctly.
- The TUI displays real simulation state.
- Resource constraints are enforced.
- Metrics are calculated correctly.
- Evaluation scenarios run automatically.
- Baseline and LLM results can be compared.
- API errors are handled safely.
- README contains setup and run instructions.
- The final demo works end-to-end.

## Final instruction to the AI IDE

Start with Milestone 0 only.

Do not generate the entire project immediately.

After each milestone, run tests, report results, and wait for confirmation before moving to the next milestone.

If you detect a simpler implementation that satisfies the requirements, prefer it over unnecessary complexity.

The goal is a reliable, demonstrable AI business simulation, not a large codebase that looks impressive in a file explorer.

Agar IDE mein **Project Rules / Agent Instructions** ka separate section hai, toh section 0 wahan daalna, aur baaki PRD ko initial task ke saath attach karna. Isse agent ko permanent coding discipline milega aur implementation plan bhi.
