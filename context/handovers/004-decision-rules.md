# Handover 004: decision rules (step 5 of 12, two commits)

**Branch:** `feature/decision-rules` (stacked on `feature/scan-flow`) · **Date:** Dec 6, 2026 · **Tests:** 140 passed, 50 skipped (later steps)

## Where the project is

- Steps 1–4 work: `python3 main.py` (no keys = demo mode) runs Scan → "Is this right?" → result.
- **Step 5 (this branch):** the result now has a real recommendation.
  - Commit 1: `DecisionAgent` rules. FLIP: BUY at ≥ 25% profit, else PASS. COLLECT: BUY if price ≤ value, PASS if above, HOLD with no price. No value, or a flip with no price, gives NOT ENOUGH DATA and says what's missing. Every answer lists its reasons. `suggest_after_change` (SELL/HOLD) is ready for step 12.
  - Commit 2: the result window shows the recommendation as a coloured banner (green BUY, red PASS, blue HOLD, orange SELL, grey NOT ENOUGH DATA) with the main reason in bold. Checked in a real window for three scans: Levi's jacket flip at $40 → BUY, Kobe card flip at $300 → PASS, plush with no price → HOLD.
- **Rule decided here (not in the SRS):** a flip with no asking price returns NOT ENOUGH DATA, because profit can't be worked out without a price.
- **Bug found and fixed:** the demo price search matched part words, so the plush maker "Ty" pulled in a "Type III jacket" sale ($30 instead of $27.50). It now matches whole words, with a test. Note the price cache keeps a lookup for 24 hours, so after changing demo data delete `data/demo/cache/` to see the new result.

## Files touched

| File | What changed |
| --- | --- |
| `model/agents/decision.py` | `run`, `decide`, `suggest_after_change` filled in |
| `tests/data/decision_cases.json` | New: 11 decide cases (incl. the exact 25% edge) + 4 after-change cases, from the SRS |
| `tests/unit/test_agents.py` | 7 decision stubs replaced by real tests (rules from the data file, reasons, missing info, same-input-same-answer) |
| `view/result_dialog.py` | Coloured recommendation banner and bold main reason |
| `tests/unit/test_views.py` | New: every recommendation has a label and a distinct colour |
| `model/market/mock_source.py` | Demo search matches whole words only |
| `tests/unit/test_demo_mode.py` | New test for the whole-word fix |
| `context/handovers/004-decision-rules.md` | This file |

## Key prompts

1. "Isn't 5 supposed to be branched off 4?" → confirmed: `git checkout -b` branches off the current branch, so step 5 stacks on step 4.
2. "Let's start, I want to hurry this and see how fast I can get this step or two." → rules built straight from SRS FR-14/15/19/29 with a data file of cases.
3. "What do I run to test?" → `python3 -m pytest tests/unit`, then a Flip scan at $40 in the app.
4. "NEXT" → coloured banner in the result window, verified with three real scans.
5. (Agent's own check during prompt 4) → the plush value looked wrong; traced to part-word matching in the demo search and fixed with a regression test.

## Handover

Decisions are done and every result now ends in a recommendation with reasons. The "Save to collection" button in `view/result_dialog.py` is still disabled; `ResultDialog.on_save` already calls `controller.save_current_item()`, which is still a stub, as is `PortfolioTrackerAgent.run`.

Merge order before starting the next step: `feature/scan-flow` into `develop`, then `feature/decision-rules` into `develop`. Next is **step 6, `feature/portfolio`, from `develop`**: fill in `Orchestrator.save_current_item` (DONE → IDLE, FR-21), `PortfolioTrackerAgent.run` (status OWNED, copy the photo into `data/photos/`, save the inventory), enable the Save button, and make the main window's Edit, Delete and Delete All work (FR-24 to FR-26) with `EditItemDialog`. Enable `test_save_only_from_done` and `test_run_saves_item_as_owned`, and put saved-item fixtures in a test data file. The inventory already persists and reloads (step 2), so the table should survive closing the app.
