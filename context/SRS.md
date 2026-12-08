# Software Requirements Specification: Collection Agent Framework

Kory Estrada, Jessica Martinez · Updated Dec 7, 2026

## 1. Introduction

### 1.1 Purpose

The Collection Agent Framework lets a collector photograph an item and get back what it is, what it is worth, and what to do with it: buy, pass, sell or hold. This document defines what version 1 must do so the design, code and tests can be checked against it.

### 1.2 Scope

The system is a desktop application with four fully implemented collecting domains: **vintage clothing**, **sports memorabilia**, **plushes** and **imported collectibles**. Four agents, coordinated by an Orchestrator, do the work:

1. Identify an item from a photo, and ask the user a question when unsure.
2. Estimate its market value from recent comparable sales pulled from marketplace sources.
3. Recommend an action based on the user's goal.
4. Keep a portfolio of saved items, revalue it on a schedule, and alert the user to large value changes.

The framework is built so a developer can add a fifth domain without changing the core agents.

### 1.3 Conventions

Functional requirements are numbered FR-n and non-functional requirements NFR-n. "Shall" marks a requirement. Priority is Essential, Important or Optional.

### 1.4 Definitions

| Term | Meaning |
| --- | --- |
| Agent | A component that reads the current state, decides on an action, uses a tool or model, and writes its result back to the state |
| Orchestrator | The controller that runs the agents in order and owns the pipeline stage |
| Pipeline stage | The current step of a scan (Idle, Perceiving, Clarifying, Confirming, Researching, Deciding, Done, No Data, Error) |
| Domain adapter | A plug-in for one collecting domain: what to look for in photos, how to search for prices, and how to score condition and authenticity |
| Market source | A tool the Research Agent calls for recent sales prices, such as a marketplace API |
| Comps | Comparable sales: recent prices of similar items, used to estimate value |
| Comps cache | Local copy of every comps lookup, used when a source is down and for repeatable tests |
| Confidence | The Perception Agent's 0 to 1 estimate that its identification is right |
| Goal | What the user wants: COLLECT (keep) or FLIP (resell for profit) |
| Portfolio | The saved inventory of items with their value history |
| Stale value | The last known value of an item whose latest revaluation failed |
| LLM | Large language model; used with vision to read photos |
| Mock mode | Running with a fake LLM and market source that return fixed answers, for tests and offline demos |
| Context directory | The `context/` folder an AI coding agent reads before working: this SRS plus one handover per commit |
| Handover | A 1–2 page record written before each commit: the ~5 most important prompts used and a short paragraph telling the next agent where to pick up |

## 2. Overall Description

### 2.1 Product perspective

The system is a standalone desktop application that uses two kinds of external service: an LLM with vision to read photos, and marketplace data sources for recent sales prices. Every price lookup is saved to a local comps cache. The cache is used when a source is unreachable, and it makes tests repeatable.

### 2.2 User classes

| User | Needs |
| --- | --- |
| Collector | Track what they own and what it is worth over time (goal: COLLECT) |
| Reseller | Decide quickly at a thrift store or show whether an item is worth buying to resell (goal: FLIP) |
| Developer | Add a new collecting domain without changing the core agents |

### 2.3 Operating environment

| Item | Requirement |
| --- | --- |
| Language | Python 3.10 or newer |
| GUI | Tkinter (bundled with Python) |
| Operating systems | macOS (demo machine); Windows and Linux supported by design |
| LLM service | Anthropic Claude API with vision; key in the ANTHROPIC_API_KEY environment variable |
| Market data | Claude with its web search tool finds recent sales and listings for the item (same ANTHROPIC_API_KEY); more `MarketSource` adapters (e.g. a direct eBay API) can be added later |
| Comps cache | Local JSON file per domain, updated on every successful lookup |
| Offline / test | Mock LLM client and mock market source, used automatically when keys are missing |
| Scheduler | Background revaluation timer that runs while the app is open |
| Storage | Local JSON for the inventory and settings; photos copied to a local folder |
| Tests and docs | pytest for unit, data and acceptance tests; pdoc for API docs |

### 2.4 Design and implementation constraints

- The code shall follow Model-View-Controller: Model (items, inventory, agents, adapters, data sources), Controller (Orchestrator), View (Tkinter windows).
- External APIs have rate limits and terms of use. The system shall respect them and cache results instead of repeating calls.
- Photos are judged by an LLM, so identification and condition are estimates, never guarantees.
- Marketplace prices reflect listings and sales, not certified appraisals.

### 2.5 Assumptions

- The user takes one clear photo of one item per scan.
- The user has an internet connection when using live services.
- At least one market source is reachable, or the comps cache holds data for common items in each domain.

### 2.6 Development process constraints

The system is built with AI coding agents. To keep that process repeatable and checkable:

- Every agent session starts from the **context directory** (`context/`): this SRS plus the newest handover.
- Every commit shall include the code change, its tests, and the test data file those tests use (under `tests/data/`).
- Before every commit, a handover is added to `context/handovers/`, numbered in order (`001-…`, `002-…`), holding the ~5 most important prompts and a short handover paragraph for the next task.
- No commit is made while any test fails.
- Work happens on feature branches merged into `develop`; `develop` merges into `master` for the v1.0 release.

## 3. System Architecture

Four agents do the work, and the Orchestrator decides which one runs next. The Perception Agent uses the LLM to read photos. The Research Agent uses marketplace sources as tools. The Decision Agent uses fixed rules, so the same inputs always give the same recommendation.

| Agent | Job | Uses | Class |
| --- | --- | --- | --- |
| Perception Agent | Identify the item, score confidence and condition, flag authenticity concerns, ask when unsure | LLM with vision + domain adapter prompt | `PerceptionAgent` |
| Research Agent | Estimate value from recent comparable sales | Market sources (tools) + comps cache, through the domain adapter | `ResearchAgent` |
| Decision Agent | Recommend BUY, PASS, SELL, HOLD or INSUFFICIENT DATA, with reasons | Rules on value, price, condition, authenticity flags and goal | `DecisionAgent` |
| Portfolio Tracker Agent | Save items, revalue the portfolio on a schedule, raise value alerts | Inventory, scheduler, Research and Decision agents | `PortfolioTrackerAgent` |
| Orchestrator (controller) | Run the agents in order, own the stage, keep the step log | Transition table | `Orchestrator` |

### 3.1 Pipeline stages

The Orchestrator is a state machine. A stage can change only along these transitions, and every change is written to the step log. The full diagram is in the SRS Doc.

| From | To |
| --- | --- |
| Idle | Perceiving (scan started, photo valid) |
| Perceiving | Clarifying (confidence < 0.70), Confirming (confidence ≥ 0.70), Error |
| Clarifying | Perceiving (user answered), Idle (cancelled), Error (2 tries failed) |
| Confirming | Researching (confirmed), Idle (cancelled) |
| Researching | Deciding (value found), No Data (no comps), Error |
| No Data | Deciding (manual value), Idle (cancelled) |
| Deciding | Done, Error |
| Done | Idle (saved or discarded) |
| Error | Idle (OK) |

### 3.2 Domain adapters

Each domain is a `DomainAdapter` subclass plus a comps cache file. The four shipped adapters are `VintageClothingAdapter`, `SportsMemorabiliaAdapter`, `PlushAdapter` and `ImportedCollectiblesAdapter`. Market data comes through `MarketSource` classes (a live marketplace source, the comps cache, and a mock for tests). Agents call only these interfaces, so adding a domain or a source changes no agent code (FR-44).

### 3.3 Model-View-Controller

| Layer | Contents | Rule |
| --- | --- | --- |
| Model | Item, Inventory, Settings, PipelineState, the four agents, LLM clients, market sources, domain adapters | Never imports View or Controller |
| Controller | Orchestrator, RevaluationScheduler | Owns the stage and the schedule; notifies Views when either changes |
| View | MainWindow and its windows: Scan, Clarify, Confirm, Result, No Data, Alert, Item Details, Settings, Edit Item | Calls only Controller methods |

## 4. Functional Requirements

Requirements are grouped by use case. Each use case becomes one acceptance test (Section 6).

### UC-1 Scan and identify an item

**Priority:** Essential · **Trigger:** user clicks Scan Item · **Precondition:** app is idle

1. The user picks a photo, a domain, a goal (COLLECT or FLIP) and an optional asking price.
2. The Perception Agent sends the photo and the domain's prompt to the LLM.
3. The agent returns the item name, attributes, a confidence score and a condition score.
4. Confidence is at or above 0.70, so the system shows the identification for confirmation (UC-4).

- FR-1: The system shall let the user choose a photo, a domain and a goal, and enter an optional asking price.
- FR-2: The Perception Agent shall return an item name, domain attributes and a confidence score from 0 to 1.
- FR-3: The system shall score condition from 0 (poor) to 1 (mint) using the domain adapter's rules.
- FR-4: The system shall show the identification and confidence to the user before valuing the item.

### UC-2 Low-confidence identification

**Priority:** Essential · **Trigger:** confidence below 0.70 · **Precondition:** UC-1 step 3

1. The pipeline pauses in the Clarifying stage.
2. A pop-up asks one question chosen by the agent (for example, "Is there a tag with a size or lot number?").
3. The user answers, and the Perception Agent runs again with the answer added.

Alternate: the user cancels → the scan ends and the app returns to idle.

- FR-5: When confidence is below 0.70, the system shall ask the user one clarifying question instead of guessing.
- FR-6: The Perception Agent shall re-run with the user's answer included.
- FR-7: After two clarifications without reaching 0.70, the system shall stop and report that the item could not be identified.

### UC-3 Unusable photo

**Priority:** Essential · **Trigger:** the user submits a file · **Precondition:** Scan dialog open

1. The system checks the file before calling the LLM.
2. The file is missing, not a JPG or PNG, or cannot be opened, so the system shows an error and keeps the dialog open.

- FR-8: The system shall reject a photo that is missing, not JPG or PNG, or unreadable, before any LLM call.
- FR-9: The error shall say in plain language what is wrong and let the user pick another file.

### UC-4 Confirm identification

**Priority:** Important · **Trigger:** identification shown · **Precondition:** confidence at or above 0.70

1. The user accepts the identification, or corrects the name or attributes.
2. The pipeline moves on to research.

- FR-10: The user shall be able to accept or correct the item name and attributes.
- FR-11: Corrected fields shall be marked user-provided and used for valuation.

### UC-5 Value and recommend

**Priority:** Essential · **Trigger:** identification confirmed · **Precondition:** UC-4 complete

1. The Research Agent builds a search from the item's attributes through the domain adapter and queries the market sources.
2. It keeps recent sales that match the item and estimates the value.
3. The Decision Agent applies its rules to the value, asking price, condition, authenticity flags and goal.
4. The result window shows the value, the comps count and sources, the recommendation and the reasons.

- FR-12: The Research Agent shall estimate value as the median price of matching sales from the last 90 days, adjusted by the condition score.
- FR-13: The result shall show how many comps the value is based on and which sources they came from.
- FR-14: For goal FLIP, the Decision Agent shall recommend BUY when (value − price) ÷ price is at least 25%, and PASS otherwise.
- FR-15: For goal COLLECT, the Decision Agent shall recommend BUY when the asking price is at or below the value, PASS when above, and HOLD when no price is given.
- FR-16: Every recommendation shall list its reasons: value, asking price, margin, condition, authenticity flags and goal.

### UC-6 No market data

**Priority:** Essential · **Trigger:** no comps match the item · **Precondition:** UC-5 step 1

1. The Research Agent retries once with a broader match, dropping the most specific attribute (for example the exact year).
2. Still no match, so the pipeline goes to the No Data stage.
3. The Decision Agent returns INSUFFICIENT DATA and lists what is missing.
4. A pop-up offers Enter Value Manually or Cancel.

- FR-17: When no comps match, the Research Agent shall query every configured source and the cache, then retry once with a broader match.
- FR-18: The system shall never invent a value when no comps match.
- FR-19: The Decision Agent shall return INSUFFICIENT DATA and name the missing information.
- FR-20: The user shall be able to enter a value manually; that value shall be marked user-provided.

### UC-7 Save item to the portfolio

**Priority:** Essential · **Trigger:** user clicks Save on the result window · **Precondition:** scan is Done

1. The Portfolio Tracker saves the item with its photo path, attributes, condition, value and date.
2. The main window shows the item and the new total portfolio value.

- FR-21: The system shall store each item with its attributes, condition, status, value and the date of each value.
- FR-22: The main window shall show all saved items and the total portfolio value.
- FR-23: The portfolio shall persist between sessions.

### UC-8 Edit or delete items

**Priority:** Important · **Trigger:** user selects an item and clicks Edit or Delete · **Precondition:** at least one saved item

1. The user changes the name, attributes or status (owned, wanted, sold), or deletes the item.
2. Delete All removes the whole portfolio after a confirmation pop-up.

- FR-24: The user shall be able to edit an item's name, attributes and status.
- FR-25: The user shall be able to delete an item and its value history.
- FR-26: The user shall be able to delete the whole portfolio after confirming.

### UC-9 Revalue the portfolio

**Priority:** Important · **Trigger:** the revaluation schedule fires, or the user clicks Revalue All · **Precondition:** at least one owned item

1. The Portfolio Tracker asks the Research Agent to revalue each owned item, in the background so the window stays usable.
2. Each new value is added to the item's history with its date.
3. Items whose value changed more than the alert threshold are listed in an alert window, each with a SELL or HOLD suggestion from the Decision Agent.

- FR-27: The Portfolio Tracker shall revalue every owned item on the schedule set in Settings, and whenever the user clicks Revalue All.
- FR-28: The system shall alert the user when an item's value changes by more than the alert threshold (default 20%).
- FR-29: For an alerted item, the Decision Agent shall suggest SELL when the value rose past the threshold and the goal is FLIP, and HOLD otherwise.
- FR-30: When revaluing an item fails, the system shall keep its last value and mark it stale.

### UC-10 AI service failure

**Priority:** Essential · **Trigger:** the LLM call fails or times out · **Precondition:** any LLM call

1. The system retries the call once.
2. The retry fails, so the pipeline goes to the Error stage and shows a plain-language message.
3. The user clicks OK, and the app returns to idle with nothing saved.

- FR-31: The system shall retry a failed or timed-out (30 s) LLM call once.
- FR-32: After the retry fails, the system shall show a plain-language error and save no partial item.
- FR-33: The application shall not crash on any external service failure.

### UC-11 View item details and value history

**Priority:** Important · **Trigger:** user double-clicks an item · **Precondition:** at least one saved item

1. The Item Details window opens with the photo, attributes, condition, authenticity flags and latest recommendation.
2. A line chart shows the item's value over time.

- FR-34: The Item Details window shall show the photo, attributes, condition, authenticity flags and latest recommendation.
- FR-35: The window shall chart every recorded value against its date.
- FR-36: Stale, cached and user-provided values shall be marked as such on the chart and in the table.

### UC-12 Configure settings

**Priority:** Important · **Trigger:** user opens Settings · **Precondition:** none

1. The user sets the revaluation schedule, the alert threshold, and the default domain and goal.
2. The window shows whether the LLM and market source keys were found.
3. The user saves, and the scheduler restarts with the new interval.

- FR-37: The user shall be able to set the revaluation schedule to off, daily or weekly.
- FR-38: The user shall be able to set the alert threshold as a percentage.
- FR-39: The user shall be able to set a default domain and goal for new scans.
- FR-40: Settings shall persist between sessions, and the window shall show whether each API key is present without showing the key.

### UC-13 Market source unavailable

**Priority:** Essential · **Trigger:** a market source fails, times out or hits its rate limit · **Precondition:** UC-5 or UC-9 lookup

1. The Research Agent skips the failed source and uses the remaining sources and the comps cache.
2. The value is shown with a "cached" label and the cache date.

- FR-41: When a market source fails, the Research Agent shall continue with the other sources and the comps cache.
- FR-42: A value based only on cached comps shall be labelled cached, with the cache date.
- FR-43: Every successful lookup shall update the comps cache.

### UC-14 Add a new domain

**Priority:** Important · **Actor:** developer · **Trigger:** a new collecting domain is needed · **Precondition:** the framework is installed

1. The developer writes one `DomainAdapter` subclass and an empty comps cache file.
2. The developer adds the adapter to the domain registry.
3. The new domain appears in the Scan window and passes the adapter contract tests.

- FR-44: A new domain shall need only an adapter class, a comps cache file and one registry entry, with no change to the agents or the Orchestrator.
- FR-45: Every registered domain shall appear in the Scan window's domain list.
- FR-46: An adapter contract test shall run against every registered adapter.

### Domain requirements

- FR-47: Each domain adapter shall provide an identification prompt, a market search built from attributes, a condition score and authenticity checks.
- FR-48: The vintage clothing adapter shall use brand, era, item type, material, tag style and listed flaws.
- FR-49: The sports memorabilia adapter shall use player, team, year, item type, autograph and grade or certification.
- FR-50: The plush adapter shall use maker, character, year, size, whether hang and tush tags are attached, and listed flaws.
- FR-51: The imported collectibles adapter shall use country of origin, maker, series, packaging condition and label language.
- FR-52: The Perception Agent shall flag authenticity concerns (for example a tag that does not match the era, or an uncertified autograph), and the Decision Agent shall include them in its reasons. The system shall never certify authenticity.
- FR-53: The Orchestrator shall keep a step log for each scan (stage, agent, result, time), shown in the result window.

## 5. Non-Functional Requirements

| ID | Category | Requirement | Verified by |
| --- | --- | --- | --- |
| NFR-1 | Accuracy | The Perception Agent shall identify at least 8 of 10 items correctly in each domain's test photo set (40 photos in total) | Manual acceptance run |
| NFR-2 | Performance | A scan shall reach a recommendation within 20 s with live services, and within 1 s in mock mode | Timed acceptance run |
| NFR-3 | Responsiveness | Revaluation and lookups shall run in the background; the window shall never freeze for more than 0.5 s | Manual check during UC-9 |
| NFR-4 | Reliability | No external failure (LLM, market source, file) shall crash the app; every failure ends in a defined stage or a cached result | UC-6, UC-10 and UC-13 tests |
| NFR-5 | Testability | Every Model and Controller class shall have pytest unit tests that run offline with the mock LLM and mock market source | pytest |
| NFR-6 | Determinism | Valuation and decision rules shall give the same output for the same input | Unit tests |
| NFR-7 | Explainability | Every recommendation shall show its reasons, comps count and sources | UC-5 test |
| NFR-8 | Traceability | The step log shall record each stage change and agent result for a scan | Unit test on the Orchestrator |
| NFR-9 | Extensibility | A new domain shall need no changes outside its adapter, cache file and registry entry | UC-14 test, FR-44 |
| NFR-10 | Maintainability | Model code shall not import View or Controller code; Views shall only call Controller methods | Code review |
| NFR-11 | API use | Lookups for the same item and source shall be reused from the cache for 24 hours instead of calling the source again | Unit test on ResearchAgent |
| NFR-12 | Usability | Messages and questions shall use plain language, never raw error codes | Acceptance screenshots |
| NFR-13 | Security | API keys shall come from environment variables and never be stored in the repository or shown in the app | .gitignore, code review, UC-12 |
| NFR-14 | Privacy | Photos shall be sent only to the LLM service, and deleting an item shall delete its photo and history | UC-8 test |
| NFR-15 | Documentation | Every public class and method shall have a docstring, and API docs shall be generated with pdoc | pdoc build |
| NFR-16 | Data correctness | Saved data (inventory, settings, comps cache) shall load back identical to what was saved; comps files shall validate (required fields present, prices positive, dates valid) and invalid records shall be rejected, not silently used | Data correctness tests |
| NFR-17 | Test data | Every test that depends on data shall load it from a versioned file under `tests/data/`, not from hand-typed values scattered through test code | Code review |

## 6. Traceability

Each use case maps to its requirements, the classes that implement them and its acceptance test in `tests/acceptance/test_use_cases.py`.

| Use case | Requirements | Main classes | Acceptance test |
| --- | --- | --- | --- |
| UC-1 Scan and identify | FR-1 to FR-4, FR-47 to FR-52 | ScanDialog, Orchestrator, PerceptionAgent, adapters | test_uc1_scan_and_identify |
| UC-2 Low confidence | FR-5 to FR-7 | PerceptionAgent, Orchestrator, ClarifyDialog | test_uc2_low_confidence |
| UC-3 Unusable photo | FR-8, FR-9 | Orchestrator, ScanDialog | test_uc3_unusable_photo |
| UC-4 Confirm identification | FR-10, FR-11 | Orchestrator, ConfirmDialog | test_uc4_confirm_identification |
| UC-5 Value and recommend | FR-12 to FR-16, FR-53 | ResearchAgent, MarketSource, DecisionAgent, ResultDialog | test_uc5_value_and_recommend |
| UC-6 No market data | FR-17 to FR-20 | ResearchAgent, DecisionAgent, NoDataDialog | test_uc6_no_market_data |
| UC-7 Save to portfolio | FR-21 to FR-23 | PortfolioTrackerAgent, Inventory, MainWindow | test_uc7_save_item |
| UC-8 Edit or delete | FR-24 to FR-26 | Inventory, MainWindow, EditItemDialog | test_uc8_edit_delete |
| UC-9 Revalue portfolio | FR-27 to FR-30 | PortfolioTrackerAgent, RevaluationScheduler, ResearchAgent, DecisionAgent, AlertDialog | test_uc9_revalue |
| UC-10 AI service failure | FR-31 to FR-33 | LLMClient, Orchestrator | test_uc10_llm_failure |
| UC-11 Item details and history | FR-34 to FR-36 | ItemDetailsWindow, Inventory | test_uc11_item_history |
| UC-12 Configure settings | FR-37 to FR-40 | Settings, SettingsDialog, RevaluationScheduler | test_uc12_settings |
| UC-13 Market source unavailable | FR-41 to FR-43 | ResearchAgent, MarketSource, CompsCache | test_uc13_source_down |
| UC-14 Add a new domain | FR-44 to FR-46 | DomainAdapter, domain registry | test_uc14_new_domain |

## 7. Out of Scope and Future Work

- Mobile or web front end.
- Buying or selling inside the app; the system recommends, and the user acts on the marketplace.
- Certified authentication or grading; the system flags concerns but never certifies.
- User accounts and cloud sync; the portfolio is stored on the user's computer.
