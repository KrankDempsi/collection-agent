# Handover 006: clarify and confirm (step 7 of 12, one commit)

**Branch:** `feature/clarify-confirm` (from `develop`) · **Date:** Dec 6, 2026 · **Tests:** 156 passed, 46 skipped (later steps)

## Where the project is

- Steps 1–6 are on `develop`: demo scans end in a recommendation, and items can be saved, edited and deleted.
- **Step 7 (this commit): the human-in-the-loop part works.**
  - When the AI is under 70% sure, a "Quick question" window shows its best guess and one question about the detail it's missing. The answer goes back to the AI, which tries again (FR-5, FR-6). After 2 answers without getting sure, the scan stops with "Try a clearer photo, or one that shows the tag or label" (FR-7). An empty answer is refused.
  - The "Is this right?" window is now editable: name and every detail. Only the fields the user actually changed are sent as corrections, and those are marked user-provided (FR-10, FR-11).
  - Checked in a real window: unsure AI → question → answer → sure → corrected era 1970s → BUY, with `user_provided_fields = ['era']`.
- **Demo mode now shows a question:** imported collectibles start unsure ("Wooden doll", 55%) and become "Vintage Japanese Kokeshi doll" after any answer, so the presentation can show UC-2 without real AI.

## Files touched

| File | What changed |
| --- | --- |
| `controller/orchestrator.py` | `submit_clarification` (counts answers, re-runs perception); gives up with a plain message after 2 answers |
| `view/clarify_dialog.py` | Built: best guess, question, answer box, Answer / Cancel scan |
| `view/confirm_dialog.py` | Editable name and details; new `corrections_from` sends only changed fields |
| `view/main_window.py` | CLARIFYING stage opens the question window instead of cancelling |
| `model/agents/llm_client.py` | `DemoLLMClient` supports [unsure, sure] replies, switching once the prompt carries "The owner adds:" |
| `data/demo/llm_replies.json` | Imported collectibles now asks a question first |
| `tests/data/clarify_sequences.json` | New: unsure→sure, unsure→unsure→sure, always unsure |
| `tests/unit/test_controller.py` | 4 tests: answer resumes, second question allowed, gives up after 2, answers only when asked |
| `tests/unit/test_views.py` | 2 tests: only changed fields become corrections; blank name ignored |
| `tests/unit/test_demo_mode.py` | Demo question test; full demo scans handle the question |
| `context/handovers/006-clarify-confirm.md` | This file |

## Key prompts

1. "Can we do this in one commit?" → step 7 delivered as a single commit (question window + editable confirm).
2. (Agent's check while building prompt 1) → the demo AI was always confident, so the question window would never appear in a demo; made one hobby start unsure.
3. (Same check) → corrections are computed as "changed fields only", so unchanged fields are never wrongly marked user-provided.

## Handover

Questions and corrections work. Two stages still end the scan with a plain message instead of their real behaviour, both in `MainWindow._show_stage`: NO_DATA shows the reason and cancels (it should offer "Enter value manually", FR-20), and ERROR shows a message. `Orchestrator.submit_manual_value` is still a stub; `ValueSource.USER` already exists for user-entered values.

**Important for step 9 (domain adapters):** each adapter's `identify_prompt(user_answer)` must include the owner's answer as `The owner adds: <answer>`. `DemoLLMClient` looks for that exact phrase to switch from its unsure reply to its sure one; the generic fallback prompt already does this.

Next is **step 8, `feature/error-handling`, from `develop`** (merge this branch first): fill in `submit_manual_value` (record a USER value, NO_DATA → DECIDING, FR-20), build `NoDataDialog` (reason + value box + Enter value / Cancel), make NO_DATA open it, and enable `test_manual_value_goes_to_deciding`. Check that a manually valued item shows "user" as its source in the table after saving.
