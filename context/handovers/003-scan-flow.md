# Handover 003: scan flow (step 4 of 12, three commits)

**Branch:** `feature/scan-flow` (from `develop`) · **Date:** Dec 5, 2026 · **Tests:** 118 passed, 57 skipped (later steps)

## Where the project is

- Steps 1–3 are on `develop`: main window, data layer, and offline fakes (AI, prices, price cache with validation).
- **Step 4 (this branch) makes a full scan work end to end on fake data:**
  - Commit 1: the Orchestrator is a real state machine. Only the SRS 3.1 transitions are allowed, every move is logged, and views are told about each change. A test checks the code's table against `tests/data/transitions.json` (copied from the SRS).
  - Commit 2: the Perception Agent checks the photo, asks the AI, and validates its JSON; the Research Agent prices the item from recent sales (median of the last 90 days, adjusted for condition), skips failed sources, falls back to the cache, and reuses lookups for 24 h. The Orchestrator runs them in order and turns any failure into a plain-language Error.
  - Commit 3: the windows. `python3 main.py` with no API keys runs **demo mode**: Scan → "Is this right?" → result with value, sales count and the agents' step log. Checked in a real Tkinter window on a virtual display for vintage clothing; `test_demo_mode.py` runs the same path for all 4 hobbies.
- **Placeholders on purpose:** Recommendation shows "—" (step 5); "Save to collection" is greyed out (step 6); the clarifying question and "no price data" show a message and cancel the scan (steps 7 and 8).

## Files touched

| File | What changed |
| --- | --- |
| `controller/orchestrator.py` | Commit 1: `_transition`, `add_listener`, `start_scan`, `cancel`, `reset`. Commit 2: `_run_until_pause` runs the agents, `confirm_identification`, `_fail` for plain-language errors |
| `model/agents/perception.py` | Photo check, AI call, JSON validation, clarifying question, generic prompt until adapters exist (step 9) |
| `model/agents/research.py` | Comps gathering with cache reuse and fallback, 90-day window, condition-adjusted median, one broader retry, injectable `today` for repeatable tests |
| `model/domains/registry.py` | `get` and `all` work |
| `model/agents/llm_client.py` | New `DemoLLMClient`: one canned answer per hobby, never runs out |
| `model/market/mock_source.py` | `match_query` keyword search and `from_demo_file` (dates stored as "days ago" so the demo never goes stale) |
| `main.py` | Demo mode when no keys: demo AI, demo prices, separate demo cache |
| `view/main_window.py` | Scan button works; opens the right pop-up per stage, after the controller call finishes |
| `view/scan_dialog.py` | Photo, hobby, goal, price; bad photo or price shows an error and stays open |
| `view/confirm_dialog.py` | Basic "Is this right?" with Confirm / Cancel (editing comes in step 7) |
| `view/result_dialog.py` | Value, source, sales count, asking price, step log; Close |
| `data/demo/llm_replies.json`, `data/demo/comps.json` | New: demo-mode data for all 4 hobbies |
| `.gitignore` | Ignore `data/demo/cache/` |
| `tests/unit/conftest.py` | New: shared `photo` and `build_pipeline` helpers, fixed test date |
| `tests/unit/test_controller.py` | 39 state-machine tests (commit 1) + pipeline tests (commit 2) |
| `tests/unit/test_agents.py` | Perception and Research tests (decision/tracker still stubs) |
| `tests/unit/test_demo_mode.py` | New: demo data is valid; a full demo scan finishes for every hobby |
| `tests/data/transitions.json`, `tests/data/llm_reply_cases.json` | New: legal/illegal moves from the SRS; good and bad AI replies |

## Key prompts

1. "Is step 4 or step 5 able to be broken off into 2–3 separate commits?" → step 4 split into state machine / agents / windows, each tested on its own.
2. "Is there any way or reason we can branch 5 off of 4 and when done merge them both to develop?" → yes: step 5 stacks on this branch because the decision rules build on it.
3. "Let's start with step 4 (1/3)." → state machine first, with a test that pins the code to the SRS statechart.
4. "Move on to 2/3." → perception and research wired into the pipeline, all failures ending in plain-language errors.
5. "Yeah." (approving 3/3 with a basic confirm pop-up pulled forward from step 7) → the first scan you can click through.

## Handover

The pipeline now runs from photo to value. The Decision Agent is still a stub: `Orchestrator._run_until_pause` already calls `decision.run(state)` in the DECIDING stage and then moves to DONE, so step 5 only has to fill in `DecisionAgent.decide` / `run` / `suggest_after_change` (FR-14, FR-15, FR-16, FR-19, FR-29) and enable the 7 decision tests in `tests/unit/test_agents.py`. The result window already prints `item.recommendation` and every line of `item.reasons`, so no view work is needed beyond what step 5 chooses to add.

Next is **step 5, `feature/decision-rules`, branched from `feature/scan-flow`** (stacked). Merge order at the end: `feature/scan-flow` into `develop` first, then `feature/decision-rules`. Put the rule cases (value, price, goal → expected recommendation) in a test data file such as `tests/data/decision_cases.json`, including the exact 25% margin boundary and the no-price and no-value cases.
