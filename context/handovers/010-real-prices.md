# Handover 010: real prices (step 11 of 12, one commit)

**Branch:** `feature/real-prices` (from `develop`) · **Date:** Dec 7, 2026 · **Tests:** 243 passed, 7 skipped (step 12)

## Where the project is

- Steps 1–10 are on `develop`; live Claude identifies real photos (tested by hand on a real JPEG).
- **Step 11 (this commit): real prices, found by an AI agent with a tool.**
  - New `ClaudeWebSource`: the Research Agent's live tool is Claude with its web search tool (`web_search_20250305`, capped at 5 searches). Claude decides what to search for on resale marketplaces and returns the sales and listings it found as JSON. The app validates every record (missing fields, zero prices, bad dates and anything older than 90 days are dropped, NFR-16) and still does all the maths with rules (median, condition, BUY/PASS), so results stay testable.
  - Failures of any kind (outage, unreadable answer, wrong key) become `MarketSourceError`, so the Research Agent falls back to the price cache (FR-41, FR-42); nothing found leads to "No price data", never an invented value (FR-18). Long searches that stop with `pause_turn` are continued, as the web search docs describe.
  - This answers the "is it really multi-agent?" question better: the Research Agent now uses an LLM that chooses its own tool calls, not just fixed rules.
  - Request shape and pricing checked against the Claude web search tool docs (Dec 2026: $10 per 1,000 searches plus tokens). Checked against the real `anthropic` package with a fake key: the request reached the API and came back as a clean source error.
- **Modes now:** one key runs both live parts. `python3 main.py` = live Claude + live web prices; `--demo-prices` = live Claude, demo prices (cheaper); `--demo` = everything demo. The title bar shows the mode.
- **Decision recorded:** we chose Claude web search over the eBay API because eBay needs developer credentials and OAuth, and its Browse API returns current listings rather than sold prices. `EbaySource` stays as an unused stub for a future direct connection. SRS 2.3 updated to match.

## Files touched

| File | What changed |
| --- | --- |
| `model/market/claude_web_source.py` | New: web search request, pause_turn continue, JSON parsing, record validation, date filter |
| `main.py` | Live prices use `ClaudeWebSource` with the same key; new `--demo-prices` flag; title says "live web search" |
| `tests/unit/test_web_source.py` | New: 13 tests with a fake API (tool settings, parsing, bad/old records dropped, empty, unreadable, outage, pause_turn, full Research Agent path, cache fallback) |
| `tests/data/web_price_replies.json` | New: good, mixed, empty, no list and broken answers |
| `tests/unit/test_main.py` | Mode tests updated for one key and `--demo-prices` |
| `context/SRS.md` | Market data row: Claude web search instead of eBay; date updated |
| `context/handovers/010-real-prices.md` | This file |

## Key prompts

1. "Okay it worked, let's get step 11 and 12 going." → live photo identification confirmed by hand before building prices.
2. "Let's do the easiest, so B?" → Claude web search chosen over the eBay API; checked the web search docs before writing code.
3. (Agent's check during prompt 2) → the docs say search errors arrive inside a 200 response and long searches can pause, so both are handled and tested.
4. (Agent's check during prompt 2) → every web result goes through the same validation as demo data, so the AI finds data but never sets a price on its own.

## Handover

Real items now get real identification and real prices. What's left from the SRS is step 12: `PortfolioTrackerAgent.revalue_all` (FR-27 to FR-30), `RevaluationScheduler` (start / stop / restart / run_now in a background thread, NFR-3), `AlertDialog`, `ItemDetailsWindow` with the value-history chart (FR-34 to FR-36), and `SettingsDialog` (FR-37 to FR-40). The main window's Revalue All and Settings buttons and double-click still say "not built yet". 7 tests are still skipped for these.

Next is **step 12, `feature/revaluation`, from `develop`** (merge this branch first). Note that with live prices each revalued item costs a web search, so Revalue All should be on-demand by default in demos, and the scheduler must never run on the GUI thread; alerts must hop back with `after()`. After step 12 comes the acceptance pass (14 use-case tests + screenshots), then the UML and statechart diagrams and slides.
