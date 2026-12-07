# Handover 009: real AI (step 10 of 12, one commit)

**Branch:** `feature/real-ai` (from `develop`) · **Date:** Dec 7, 2026 · **Tests:** 233 passed, 7 skipped (steps 11–12)

## Where the project is

- Steps 1–9 are on `develop`: the full scan flow with 4 hobby adapters runs in demo mode.
- **Step 10 (this commit): Claude can read real photos.**
  - `ClaudeClient` sends the photo as a base64 image block followed by the hobby's prompt to `claude-sonnet-5-5`, keeps only the text blocks of the answer, and turns any failure into `LLMError` after exactly one retry (SDK retries off, 30 s timeout) (FR-31, FR-32). The call shape and model ID were checked against the Claude docs, and checked against the real `anthropic` 2.18 package with a fake key: the request reached the API and came back as a clean error.
  - Photos over 7 MB are refused before any AI call (Claude's limit is 10 MB once base64-encoded).
  - AI errors now say how to fix them: wrong key, out of credits, or package missing; otherwise "Couldn't reach the AI service" (NFR-12).
  - **Live and demo modes:** `python3 main.py` uses live Claude when `ANTHROPIC_API_KEY` is set; `python3 main.py --demo` forces demo mode even with the key set. The window title shows which mode is on (`AI: live Claude · Prices: demo`).
- All tests use a fake API object; none touch the network or spend credits (NFR-5).

## How to run live (keep the key out of the repo, NFR-13)

```
python3 -m pip install anthropic
export ANTHROPIC_API_KEY="sk-ant-..."     # in the terminal only, never in a file in the repo
python3 main.py                            # live Claude, demo prices
python3 main.py --demo                     # back to full demo
```

## Files touched

| File | What changed |
| --- | --- |
| `model/agents/llm_client.py` | `ClaudeClient` built: image + prompt, one retry, text-only answer, injectable fake API, lazy `anthropic` import |
| `model/agents/perception.py` | Photos over 7 MB refused |
| `controller/orchestrator.py` | `friendly_ai_error`: key / credits / package / generic messages |
| `main.py` | `--demo` flag, `pick_modes`, mode shown in the window title and terminal |
| `tests/unit/test_agents.py` | 9 ClaudeClient tests with a fake API (image block, PNG, text only, thinking blocks skipped, retry once, give up after retry, empty answer, bad type, full scan) + photo size test |
| `tests/unit/test_main.py` | New: mode selection (no keys, keys, --demo wins, AI and prices separate) |
| `tests/unit/test_controller.py`, `tests/data/ai_error_messages.json` | Raw AI errors → plain messages |
| `context/handovers/009-real-ai.md` | This file |

## Key prompts

1. "Is this really a multiple agent project?" → honest answer: a multi-agent pipeline (orchestrated workflow), with only Perception using an LLM; an LLM-driven Research agent was offered as an optional upgrade.
2. "Will it make things more complicated?" → about one extra commit, but not required and time is short; deferred to a bonus step if time remains.
3. "Claude is my only AI subscription, is it worth it?" → the API is billed separately from a Claude subscription; build step 10 either way, decide on credits later.
4. "I'm going to do it, if anything we will have a demo and a live demo setting." → `--demo` flag and mode in the title bar.
5. (Agent's check during prompt 4) → a wrong key showed "Couldn't reach the AI service", which would mislead during a live demo; errors now name the fix.

## Handover

Live AI works; prices are still demo-only. `EbaySource.search` and `_to_keywords` in `model/market/ebay_source.py` are stubs, and `main.py` switches to them as soon as `EBAY_APP_ID` is set, so don't set it until step 11 is done.

Next is **step 11, `feature/real-prices`, from `develop`** (merge this branch first). Check eBay's current Browse API docs before writing anything: it needs an OAuth application token (client credentials), not just an app ID, and it returns **active listings**, not sold prices (see the SRS note on comps). Map results to `Comp` (title, price, date, source "ebay", url), raise `MarketSourceError` on HTTP errors, timeouts and rate limits (UC-13), and test with a fake HTTP layer and a saved sample response in `tests/data/`. If eBay access isn't available in time, a reasonable fallback is to keep demo prices and say so in the presentation.
