# Handover 008: domain adapters (step 9 of 12, one commit)

**Branch:** `feature/domain-adapters` (from `develop`) · **Date:** Dec 7, 2026 · **Tests:** 215 passed, 9 skipped (steps 10–12)

## Where the project is

- Steps 1–8 are on `develop`: full scan flow with questions, corrections, no-data entry, recommendations, and a saved collection.
- **Step 9 (this commit): each hobby now applies its own rules (FR-47 to FR-52).**

| Hobby | Prompt asks for | Search (main identifier first) | Broader retry drops | Condition | Authenticity warning |
| --- | --- | --- | --- | --- | --- |
| Vintage clothing | brand, era, tag style, fabric, flaws | brand, item type, era | era, then item type | 1.0 minus 0.15 per flaw | tag style not used in that era (e.g. "made in china" on a 1960s jacket) |
| Sports memorabilia | player, team, year, autograph, grade | player, item type, year, grade (+ signed) | grade, year, autograph | grade number / 10 (PSA 8 → 0.8), else flaws | signed but no PSA/DNA, JSA or Beckett |
| Plushes | maker, character, hang tag, tush tag | maker, character, size, year | year, then size | −0.2 per missing tag, −0.15 per flaw | no tush tag |
| Imported collectibles | country, maker, series, packaging, label language | series, maker, country | maker, then country | packaging (sealed 1.0 … damaged 0.4) | label language doesn't match the country |

- Shared helpers live in `DomainAdapter` (prompt template, query building, broadening, flaw scoring), so each hobby file is short. Every prompt names only its own hobby and passes the owner's answer as `The owner adds: …`.
- The broader retry (FR-17) now actually happens in the app, because `broaden_query` returns real queries.
- Condition now comes from the adapter's rules, not the AI's guess (FR-3); the AI's estimate is only a backup.
- Checked in a real window: all 4 demo hobbies scan to a result; the signed Kobe card shows "The autograph isn't certified…".
- **Bug found and fixed:** the Kobe card's "PSA 8" card grade was counted as autograph certification. PSA grades the card; PSA/DNA authenticates signatures. Regression test added.

## Files touched

| File | What changed |
| --- | --- |
| `model/domains/adapter.py` | Shared helpers: `_prompt`, `_query`, `_broaden`, `_flaw_score`, `_is_no`, `_year` |
| `model/domains/vintage_clothing.py` | Filled in; tag-style-by-era table |
| `model/domains/sports_memorabilia.py` | Filled in; grade parsing, autograph certifiers |
| `model/domains/plush.py` | Filled in; tag penalties |
| `model/domains/imported_collectibles.py` | Filled in; packaging scores, country → label language table |
| `model/agents/perception.py`, `model/agents/research.py` | Comments updated: fallbacks are now backups, not temporary |
| `data/demo/llm_replies.json` | Demo answers carry flaws, tags, grade, an uncertified autograph, packaging and label language |
| `tests/data/adapter_samples.json` | New: clean / flawed / flagged attributes and expected scores for every hobby |
| `tests/unit/test_adapters.py` | 36 contract stubs replaced by real tests run against every registered adapter, plus 4 hobby-specific rule tests and a demo-prompt check |
| `tests/unit/test_agents.py`, `tests/data/llm_reply_cases.json` | Condition-from-adapter and adapter-flag tests replace the step 4 placeholder |
| `context/handovers/008-domain-adapters.md` | This file |

## Key prompts

1. "Can we branch 9 off 8 after?" → no dependency, so 9 branches from `develop`.
2. "Okay you can start." → all 4 adapters built from SRS FR-47 to FR-52, with contract tests that run on every registered hobby (FR-46).
3. (Agent's check during prompt 2) → the demo AI picks its answer by the hobby name in the prompt, so a test now fails if any prompt names another hobby.
4. (Agent's check during prompt 2) → a real-window run showed the signed Kobe card with no warning; traced to "PSA 8" being read as autograph proof and fixed.

## Handover

Everything runs on demo data. The two real services are still stubs: `ClaudeClient.complete` / `_encode_image` in `model/agents/llm_client.py` (step 10) and `EbaySource.search` / `_to_keywords` in `model/market/ebay_source.py` (step 11). `main.py` already switches to them when `ANTHROPIC_API_KEY` / `EBAY_APP_ID` are set, so **don't set those keys until the matching step is done** or scans will fail with "Couldn't reach the AI service".

Next is **step 10, `feature/real-ai`, from `develop`** (merge this branch first): implement `ClaudeClient` with the `anthropic` package (base64 JPG/PNG image + the adapter prompt, 30 s timeout, one retry, then `LLMError`, FR-31/32), and enable the 2 ClaudeClient tests in `tests/unit/test_agents.py` using a fake API object, never the network (NFR-5). Check the current model name and SDK call shape in Anthropic's docs before writing it.
