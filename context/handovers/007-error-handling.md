# Handover 007: no price data (step 8 of 12, one commit)

**Branch:** `feature/error-handling` (from `develop`) · **Date:** Dec 6, 2026 · **Tests:** 172 passed, 45 skipped (later steps)

## Where the project is

- Steps 1–7 are on `develop`: scan, question, editable confirm, recommendation, save / edit / delete.
- **Step 8 (this commit): "no price data" is handled instead of ending the scan.**
  - When no sales match, a "No price data" window says what's missing and that the app won't guess (FR-18, FR-19). The user can type a value ("$120", "1,250") or cancel. Zero, negative and non-numbers are refused.
  - The typed value is recorded as source **user** (FR-20): the decision still runs on it, its reasons say "entered by you, no sales data", the result says "Value entered by you", and the table shows **user** after saving.
  - Every other failure (bad photo, AI down, unreadable AI reply, unsure after 2 answers) already ends in a plain-language message from steps 4 and 7. Together that covers UC-3, UC-6 and UC-10's no-crash requirement (FR-33).
  - Checked in a real window: change brand to Wrangler in the confirm window → No price data → "free" refused → $150 → BUY → saved with source user.
- **Demo search changed:** demo comps now match only when the sale names the item's main identifier (brand, player, maker or country). Before, any word matched ("jacket" matched every jacket), so the demo could never reach No price data. Demo tip: change the brand in the confirm window to show UC-6.

## Files touched

| File | What changed |
| --- | --- |
| `controller/orchestrator.py` | `submit_manual_value`: positive values only, recorded as USER, NO_DATA → DECIDING |
| `model/agents/decision.py` | Reasons say "(entered by you, no sales data)" for user values |
| `view/no_data_dialog.py` | Built: reason, "won't guess" note, value box, Use this value / Cancel scan; `parse_value` helper |
| `view/main_window.py` | NO_DATA opens the dialog instead of cancelling |
| `view/result_dialog.py` | Shows "Value entered by you" instead of a sales count for user values |
| `model/market/mock_source.py` | Demo search requires the main identifier as a whole word |
| `data/demo/comps.json` | One Kokeshi title now says "Japan" so the country identifier matches |
| `tests/data/manual_values.json` | New: what users might type, valid and invalid |
| `tests/unit/test_controller.py` | Manual value → decision, survives saving, must be positive, only when no data |
| `tests/unit/test_views.py` | `parse_value` cases from the data file |
| `tests/unit/test_demo_mode.py` | Demo reaches No price data when the brand is changed |
| `context/handovers/007-error-handling.md` | This file |

## Key prompts

1. "Can we branch 9 off 8 after, or does that not work well?" → it works, but 9 doesn't depend on 8, so 9 branches from `develop` as normal.
2. "Okay then we won't do that, let's get 8 started." → manual value entry for no price data.
3. (Agent's check while building prompt 2) → the demo search matched any word, so the demo could never show no price data; tightened to the main identifier.
4. (Same check) → user-entered values are labelled everywhere they appear, so a guess is never shown as market data.

## Handover

All error paths now end in a defined, plain-language outcome. The domain adapters are still stubs: identification uses a generic fallback prompt, searches use the raw attributes, condition comes from the AI's own estimate, and `broaden_query` returns nothing (so FR-17's broader retry never happens in the app yet). `tests/unit/test_adapters.py` has 36 skipped contract tests waiting for them.

Next is **step 9, `feature/domain-adapters`, from `develop`** (merge this branch first): fill in all 4 adapters (FR-47 to FR-52): `identify_prompt` (must include `The owner adds: <answer>` for the demo, see handover 006), `build_query` (main identifier first, it drives the demo search), `broaden_query` (drop the most specific field each time, None when nothing is left), `score_condition` (0–1 from flaws / grade / tags / packaging) and `check_authenticity`. Then enable the contract tests, which run against every registered adapter, and add the 4 domain-specific authenticity tests with a test data file of sample attributes per hobby.
