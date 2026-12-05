# Handover 002: mock services (step 3 of 12)

**Branch:** `feature/mock-services` (from `develop`) · **Date:** Dec 4, 2026 · **Tests:** 36 passed (19 new in `tests/unit/test_mock_services.py` + 17 from step 2)

## Where the project is

- Steps 1–2 are on `master` and `develop`: the main window opens, and the data layer (Item, Inventory, Settings, PipelineState) is done and tested.
- **Step 3 (this commit):** the system can now run with no internet. A fake AI (`MockLLMClient`) and a fake price source (`MockMarketSource`) stand in for Claude and eBay, and `CompsCache` stores every price lookup per domain so it can be reused for 24 hours or used as a backup when a source is down.
- **Data correctness (NFR-16) is now enforced:** `Comp.from_dict` rejects records with missing fields, zero or negative prices, non-number prices or bad dates, and the cache skips bad records instead of using them.
- **Test data (NFR-17):** all new tests load their data from `tests/data/`.

## Files touched

| File | What changed |
| --- | --- |
| `model/market/source.py` | `Comp` gained `to_dict` / `from_dict` with validation; new `CompValidationError` |
| `model/market/mock_source.py` | `search` filled in (records calls, can simulate an outage, filters by date); new `from_file` loader for test data |
| `model/market/comps_cache.py` | `get`, `put`, `search` and `_key` filled in: one JSON file per domain, 24-hour reuse, closest-match fallback, bad records skipped |
| `model/agents/llm_client.py` | `MockLLMClient.complete` filled in: canned replies in order, simulated failures, error when out of replies. `ClaudeClient` still a stub (step 10) |
| `tests/unit/test_mock_services.py` | New: 19 tests covering data correctness, the mock source, the cache and the mock AI |
| `tests/data/mock_comps.json` | New: valid sample comps for all 4 domains |
| `tests/data/bad_comps.json` | New: 6 deliberately broken records, one per validation rule |
| `tests/data/mock_llm_replies.json` | New: canned AI replies (one confident, one not) for later perception tests |
| `context/handovers/002-mock-services.md` | This file |

## Key prompts

1. "Read context/SRS.md and context/handovers/001-core-data.md, then do step 3." → the standard start for every step: the agent works from the context directory, not from memory.
2. "Ready to start step 3." → scope confirmed from handover 001: mock AI, mock prices, comps cache, data validation, test data file; no agents or views.
3. "How do I get the current branch/repo to read the context folder and correct files… will this be automated later?" → answer: Claude Code reads the repo directly, and a root `CLAUDE.md` can make reading `context/` automatic each session.
4. "Just to be clear the handover docs explain each file and what's going on with file changes." → added the "Files touched" section to the handover format.
5. "From now on we can start adding a list of files touched." → every handover from 002 on lists each file changed and why.

## Handover

Everything below the agents can now run offline and is tested, so step 4 can wire a full fake scan end to end. Use `MockLLMClient` with replies shaped like `tests/data/mock_llm_replies.json` (JSON text with `name`, `confidence`, `attributes`) and `MockMarketSource.from_file(...)` for prices. Do not build validation into agents; `Comp.from_dict` already guards price data.

Next is **step 4, `feature/scan-flow`**, from `develop`: Scan pop-up → Orchestrator → result pop-up using fake data. That needs the Orchestrator's `_transition`, `start_scan` and `_run_until_pause`; a minimal `PerceptionAgent.run` that parses the mock reply; a minimal `ResearchAgent.run` using the mock source and cache; `ScanDialog` and `ResultDialog`; and `DomainRegistry.get/all`. Two things to watch: adapter prompts are still stubs (full adapters are step 9), so give perception a simple fallback prompt for now; and `main.py` currently builds `MockLLMClient()` with no replies, so mock mode needs demo replies and demo comps (e.g. `data/demo/`) for the app to show a result. Leave the BUY/PASS rules to step 5. Add a test data file for the scan-flow tests and keep `python3 main.py` opening.
