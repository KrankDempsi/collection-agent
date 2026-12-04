# Handover 001: core data (step 2 of 12)

**Branch:** `feature/core-data` · **Date:** Dec 2, 2026 · **Tests:** 17 passed (`tests/unit/test_model.py`)

## Where the project is

- **Skeleton (master):** every class and method from the SRS is stubbed with a docstring tagged to its FR/NFR; 116 test stubs exist and are skipped until filled in.
- **Step 1, app shell (master):** `python3 main.py` opens the main window with the toolbar, an empty collection table and the status bar. Buttons only say "not built yet".
- **Step 2, core data (this commit):** `Item`, `Inventory`, `Settings` and `PipelineState` work. Items keep a dated value history with a source (live, cached, user, stale); the inventory adds, edits, deletes (including the stored photo, never the user's original) and saves to JSON; settings save and load; the pipeline state keeps a step log.
- **Also added this commit:** the context directory (`context/SRS.md` + this handover). The SRS gained section 2.6 (development process), NFR-16 (data correctness) and NFR-17 (test data files).

## Key prompts

1. "This needs to be everything and a passable project, start with that, make the SRS from that." → full-scope SRS: 4 agents, 4 domains, 14 use cases, FR-1 to FR-53.
2. "Remake that first step folder skeleton… I just need the code so we can start getting things going." → code-only MVC skeleton, every stub tagged to the SRS.
3. "Split up that zip and its contents into digestible chunks… a progressive list… I want a working thing I can run." → the 12-step build order, each step runnable.
4. "Let's start with number one of 12, give me update code/file only that is needed for now." → step 1 main window.
5. "Each commit should have tests/test data and a context file… a handover doc for the next task when the agent needs to read it." → this context directory and handover format.

## Handover

The data layer is finished and tested, so nothing above it needs to touch JSON or value history directly; use `Item.record_value`, `Inventory.add/save/load` and `Settings.load`. Note one gap: step 2's tests build their data inline. NFR-17 now says test data belongs in `tests/data/`, so starting with step 3 every new test loads its data from a file there (moving the step 2 fixtures is optional cleanup, not required).

Next is **step 3, `feature/mock-services`**, branched from `develop` (create `develop` from master after this commit merges). Fill in `MockLLMClient` (canned replies in order, `fail_times` raising `LLMError`), `MockMarketSource` (preset comps, `fail=True` raising `MarketSourceError`) and `CompsCache` (`get`/`put`/`search` per domain JSON, 24-hour reuse). Add `tests/data/mock_comps.json` and a data correctness test that rejects bad comps records (missing fields, non-positive prices, bad dates) per NFR-16. Don't touch the agents or views yet; the done check is green tests plus `python3 main.py` still opening.
