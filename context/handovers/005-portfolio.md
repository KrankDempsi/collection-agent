# Handover 005: portfolio (step 6 of 12, two commits)

**Branch:** `feature/portfolio` (from `develop`) · **Date:** Dec 6, 2026 · **Tests:** 149 passed, 48 skipped (later steps)

## Where the project is

- Steps 1–5 are on `develop`: a demo-mode scan ends in a coloured BUY / PASS / HOLD / NOT ENOUGH DATA with reasons.
- **Step 6 (this branch): the collection is real.**
  - Commit 1: "Save to collection" works. `PortfolioTrackerAgent.run` marks the item OWNED, copies the photo into `data/photos/` (the user's original is never touched or deleted), and saves the inventory to disk. `Orchestrator.save_current_item` only works on a finished scan. Checked in a real window: saved item shows in the table, total updates, and it is still there after restarting the app.
  - Commit 2: Edit, Delete and Delete All work. Delete and Delete All ask first; selecting nothing gives a "pick an item first" message. Checked in a real window with three saved items: edit name and status, delete one (its stored photo is removed), delete all.
- **Design rule applied:** the SRS (NFR-10) says views change data only through the controller, so the windows call new `Orchestrator.update_item / delete_item / delete_all_items` methods instead of touching the inventory directly. Views still *read* the inventory to draw the table.
- **Open question for the team:** the total at the bottom adds up every saved item, including ones marked "wanted". It probably should count only "owned" items. Not changed yet.

## Files touched

| File | What changed |
| --- | --- |
| `model/agents/portfolio_tracker.py` | `run` saves the item as OWNED, copies the photo, writes to disk |
| `controller/orchestrator.py` | Commit 1: `save_current_item`. Commit 2: `update_item`, `delete_item`, `delete_all_items` |
| `view/result_dialog.py` | Save button enabled |
| `view/edit_item_dialog.py` | Name, details and status form; saves through the controller |
| `view/main_window.py` | Edit, Delete (confirm), Delete All (confirm), "pick an item first" message |
| `tests/unit/conftest.py` | Test pipeline now has a real tracker and inventory in a temp folder |
| `tests/unit/test_agents.py` | Tracker tests: saved as owned, photo copied, original untouched, missing photo handled |
| `tests/unit/test_controller.py` | Save only from a finished scan; full scan → save → reload; edit / delete / delete all from saved data |
| `tests/data/saved_items.json` | New: 3 saved items (jacket, Kobe card, plush) used by the edit/delete tests |
| `context/handovers/005-portfolio.md` | This file |

## Key prompts

1. "Yeah let's start it." (step 6) → save first, edit/delete second, each committed separately.
2. "Added all, give me test command then commit." → run the tests, then commit only on green.
3. "Yes." (approving 6/2 scope) → edit, delete, delete all with confirmation prompts.
4. (Agent's own call during prompt 3) → windows were about to write to the inventory directly; routed through the controller instead to follow NFR-10.
5. (Agent's own check during prompt 3) → noticed the total includes "wanted" items; flagged for the team rather than changed silently.

## Handover

Saving, editing and deleting are done and tested. Two things are still placeholders in the scan flow, both in `MainWindow._show_stage`: the CLARIFYING stage just shows the question and cancels, and the CONFIRMING dialog has no way to correct the details. `PerceptionAgent` already builds the question, re-runs with `state.user_answer`, and has `can_clarify_again` (max 2); `Orchestrator.confirm_identification(corrections)` already marks corrected fields as user-provided.

Next is **step 7, `feature/clarify-confirm`, from `develop`** (merge `feature/portfolio` into `develop` first): fill in `Orchestrator.submit_clarification` (count the question, CLARIFYING → PERCEIVING, re-run; after 2 failed answers go to ERROR, FR-7), build `ClarifyDialog` (question, answer box, Submit / Cancel), make `ConfirmDialog` editable (name + each detail; send only changed fields as corrections), and enable `test_answer_resumes_perceiving` and `test_two_failed_clarifications_go_to_error`. Add a test data file of AI replies that go unsure → sure and unsure → unsure → unsure.
