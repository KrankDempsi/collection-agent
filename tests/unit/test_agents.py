"""Unit tests: the four agents. All offline with mocks (NFR-5); data from tests/data/ (NFR-17)."""
import base64
import os
from datetime import date
from types import SimpleNamespace

import pytest

from model.agents.decision import DecisionAgent
from model.agents.llm_client import ClaudeClient, LLMError, MockLLMClient
from model.agents.perception import PerceptionAgent
from model.agents.portfolio_tracker import PortfolioTrackerAgent
from model.agents.research import ResearchAgent
from model.domains.adapter import DomainAdapter
from model.domains.registry import DomainRegistry
from model.inventory import Inventory
from model.item import Goal, Item, ItemStatus, Recommendation, ValueSource
from model.market.comps_cache import CompsCache
from model.market.mock_source import MockMarketSource
from model.market.source import Comp, MarketSource
from model.pipeline_state import PipelineState
from model.settings import Settings
from tests.unit.conftest import DATA, TODAY, load_data

todo = pytest.mark.skip(reason="stub: later step")
REPLIES = load_data("mock_llm_replies.json")       # [0] confident jacket, [1] unsure jacket
CASES = load_data("llm_reply_cases.json")
COMPS_FILE = os.path.join(DATA, "mock_comps.json")


def perceive(replies, photo, user_answer=None, item=None):
    agent = PerceptionAgent(MockLLMClient(list(replies)), DomainRegistry())
    state = PipelineState(photo_path=photo, domain="vintage_clothing", goal=Goal.FLIP, asking_price=40.0)
    state.user_answer, state.item = user_answer, item
    agent.run(state)
    return agent, state


# ---------- PerceptionAgent ----------

def test_validate_photo_missing_file(tmp_path):  # FR-8, FR-9
    assert "couldn't be found" in PerceptionAgent.validate_photo(str(tmp_path / "nope.jpg"))


def test_validate_photo_wrong_extension(tmp_path):  # FR-8
    gif = tmp_path / "cat.gif"
    gif.write_bytes(b"GIF89a")
    assert "JPG or PNG" in PerceptionAgent.validate_photo(str(gif))


def test_validate_photo_empty_file(tmp_path):  # FR-8
    empty = tmp_path / "empty.png"
    empty.write_bytes(b"")
    assert "empty" in PerceptionAgent.validate_photo(str(empty))


def test_validate_photo_ok(photo):  # FR-8
    assert PerceptionAgent.validate_photo(photo) is None


def test_run_fills_item_from_llm_json(photo):  # FR-2
    _, state = perceive(REPLIES, photo)
    item = state.item
    assert item.name == "Levi's Type III trucker jacket"
    assert item.confidence == 0.85
    assert item.attributes["brand"] == "Levi's"
    assert (item.photo_path, item.goal, item.asking_price) == (photo, Goal.FLIP, 40.0)
    assert state.step_log[-1].agent == "perception"


def test_condition_comes_from_adapter_rules_not_ai_guess(photo):  # FR-3
    _, state = perceive([CASES["with_flaws"]], photo)        # AI says 0.95, but lists 2 flaws
    assert state.item.condition_score == 0.7                  # vintage rule: 1.0 - 2 x 0.15


def test_adapter_authenticity_flags_added(photo):  # FR-52
    _, state = perceive([CASES["tag_mismatch"]], photo)      # 1960s jacket with a "made in china" tag
    assert any("1990" in f for f in state.item.authenticity_flags)


def test_needs_clarification_below_threshold(photo):  # FR-5
    agent, sure = perceive(REPLIES[:1], photo)
    assert not agent.needs_clarification(sure)
    agent, unsure = perceive(REPLIES[1:], photo)
    assert agent.needs_clarification(unsure)


def test_question_asks_about_a_missing_attribute(photo):  # FR-5
    agent, state = perceive(REPLIES[1:], photo)          # only item_type is known
    assert "brand" in agent.build_question(state)


def test_rerun_includes_user_answer_and_keeps_item(photo):  # FR-6
    agent, first = perceive(REPLIES[1:], photo)
    item_id = first.item.item_id
    agent2 = PerceptionAgent(MockLLMClient(REPLIES[:1]), DomainRegistry())
    first.user_answer = "it has a red tab"
    agent2.run(first)
    assert "red tab" in agent2.llm.calls[-1][0]
    assert first.item.item_id == item_id and first.item.confidence == 0.85


def test_cannot_clarify_after_two(photo):  # FR-7
    agent, state = perceive(REPLIES[1:], photo)
    state.clarification_count = 2
    assert not agent.can_clarify_again(state)


def test_authenticity_flags_set(photo):  # FR-52
    _, state = perceive([CASES["with_notes"]], photo)
    assert state.item.authenticity_flags == ["tag style looks newer than the 1980s"]


@pytest.mark.parametrize("bad", CASES["bad"], ids=lambda b: b["case"])
def test_bad_ai_replies_rejected(bad, photo):  # NFR-16 for AI output
    with pytest.raises(ValueError):
        perceive([bad["reply"]], photo)


def test_code_fenced_reply_accepted(photo):
    _, state = perceive([CASES["fenced"]], photo)
    assert state.item.name == "Levi's jacket"


# ---------- ResearchAgent ----------

class QuerySource(MarketSource):
    """Returns the comps only when the query does NOT contain the given field (for the broaden test)."""
    name = "query-source"

    def __init__(self, comps, refuse_field):
        self.comps, self.refuse_field, self.calls = comps, refuse_field, []

    def search(self, query, since):
        self.calls.append(dict(query))
        return [] if self.refuse_field in query else [c for c in self.comps if c.date >= since]


class BroadeningAdapter(DomainAdapter):
    """Minimal vintage adapter whose broaden_query drops era (real adapters come in step 9)."""
    name, display_name = "vintage_clothing", "Vintage clothing"
    attribute_keys = ["brand", "era", "item_type"]
    def identify_prompt(self, user_answer=None): return "identify"
    def build_query(self, attributes): return dict(attributes)
    def broaden_query(self, query): return {k: v for k, v in query.items() if k != "era"}
    def score_condition(self, attributes): return 1.0
    def check_authenticity(self, attributes): return []


def jacket(condition=1.0):
    return Item(item_id="j1", domain="vintage_clothing", name="Levi's jacket", condition_score=condition,
                attributes={"brand": "Levi's", "era": "1980s", "item_type": "jacket"})


def comps():
    return [Comp.from_dict(r) for r in load_data("mock_comps.json")["vintage_clothing"]]


def research(sources, tmp_path, registry=None):
    return ResearchAgent(sources, CompsCache(str(tmp_path / "cache")), registry or DomainRegistry(),
                         today=lambda: TODAY)


def scan_state(item):
    state = PipelineState(photo_path="x.jpg", domain=item.domain, goal=Goal.FLIP)
    state.item = item
    return state


def test_estimate_is_median_adjusted_by_condition():  # FR-12
    recent = [c for c in comps() if c.date >= date(2026, 9, 2)]     # 95, 110, 80 -> median 95
    assert ResearchAgent.estimate(recent, 1.0) == 95.0
    assert ResearchAgent.estimate(recent, 0.6) == 76.0               # 95 * (0.5 + 0.5*0.6)
    assert ResearchAgent.estimate(recent, 0.0) == 47.5


def test_ignores_comps_older_than_90_days(tmp_path):  # FR-12
    value, _, used = research([MockMarketSource.from_file(COMPS_FILE, "vintage_clothing")], tmp_path).value_item(jacket())
    assert len(used) == 3 and value == 95.0                            # the $40 May sale is excluded


def test_records_value_comps_count_and_sources(tmp_path):  # FR-13
    state = scan_state(jacket())
    research([MockMarketSource.from_file(COMPS_FILE, "vintage_clothing")], tmp_path).run(state)
    item = state.item
    assert (item.estimated_value, item.value_source) == (95.0, ValueSource.LIVE)
    assert item.comps_count == 3 and item.comps_sources == ["mock"]


def test_broadens_query_once_when_no_match(tmp_path):  # FR-17
    source = QuerySource(comps(), refuse_field="era")
    agent = research([source], tmp_path, DomainRegistry([BroadeningAdapter]))
    value, _, _ = agent.value_item(jacket())
    assert value == 95.0
    assert "era" in source.calls[0] and "era" not in source.calls[1]


def test_no_comps_sets_no_data_reason_and_no_value(tmp_path):  # FR-18
    state = scan_state(jacket())
    research([MockMarketSource([])], tmp_path).run(state)
    assert state.no_data_reason and state.item.estimated_value is None


def test_failed_source_skipped_others_used(tmp_path):  # FR-41
    down = MockMarketSource(fail=True)
    up = MockMarketSource.from_file(COMPS_FILE, "vintage_clothing")
    value, source, _ = research([down, up], tmp_path).value_item(jacket())
    assert value == 95.0 and source == ValueSource.LIVE and down.calls


def test_all_sources_down_uses_cache_marked_cached(tmp_path):  # FR-42
    cache = CompsCache(str(tmp_path / "cache"))
    cache.put("vintage_clothing", {"brand": "Levi's"}, comps())       # an older, broader lookup
    agent = ResearchAgent([MockMarketSource(fail=True)], cache, DomainRegistry(), today=lambda: TODAY)
    value, source, _ = agent.value_item(jacket())
    assert value == 95.0 and source == ValueSource.CACHED


def test_successful_lookup_updates_cache(tmp_path):  # FR-43
    agent = research([MockMarketSource.from_file(COMPS_FILE, "vintage_clothing")], tmp_path)
    agent.value_item(jacket())
    query = {"brand": "Levi's", "era": "1980s", "item_type": "jacket"}
    assert agent.cache.get("vintage_clothing", query) is not None


def test_fresh_cache_reused_within_24h(tmp_path):  # NFR-11
    source = MockMarketSource.from_file(COMPS_FILE, "vintage_clothing")
    agent = research([source], tmp_path)
    agent.value_item(jacket())
    agent.value_item(jacket())
    assert len(source.calls) == 1                                       # second lookup came from the cache


# ---------- DecisionAgent ----------

DECISIONS = load_data("decision_cases.json")


def priced_item(goal, value, price, flags=()):
    item = Item(item_id="d1", domain="vintage_clothing", name="Levi's jacket", goal=Goal(goal),
                asking_price=price, condition_score=0.9, authenticity_flags=list(flags))
    if value is not None:
        item.record_value(value, ValueSource.LIVE)
    return item


@pytest.mark.parametrize("c", DECISIONS["decide"], ids=lambda c: c["case"])
def test_decision_rules(c):  # FR-14, FR-15, FR-19
    item = priced_item(c["goal"], c["value"], c["price"])
    rec, reasons = DecisionAgent().decide(item, item.goal)
    assert rec == Recommendation(c["expect"])
    assert reasons                                       # never an answer without a reason


def test_reasons_include_all_factors():  # FR-16
    item = priced_item("flip", 52.0, 40.0, flags=["tag looks newer than the era"])
    _, reasons = DecisionAgent().decide(item, item.goal)
    text = " | ".join(reasons)
    for expected in ("30%", "$52.00", "$40.00", "Condition: 90%", "tag looks newer", "Goal: flip"):
        assert expected in text


def test_insufficient_data_names_whats_missing():  # FR-19
    _, no_value = DecisionAgent().decide(priced_item("collect", None, None), Goal.COLLECT)
    _, no_price = DecisionAgent().decide(priced_item("flip", 95.0, None), Goal.FLIP)
    assert "market value" in no_value[0] and "asking price" in no_price[0]


def test_same_input_same_answer():  # NFR-6
    item = priced_item("flip", 52.0, 40.0)
    assert DecisionAgent().decide(item, item.goal) == DecisionAgent().decide(item, item.goal)


def test_run_sets_item_and_logs():
    state = PipelineState(photo_path="x.jpg", domain="vintage_clothing", goal=Goal.FLIP)
    state.item = priced_item("flip", 52.0, 40.0)
    DecisionAgent().run(state)
    assert state.item.recommendation == Recommendation.BUY and state.item.reasons
    assert state.step_log[-1].agent == "decision"


@pytest.mark.parametrize("c", DECISIONS["after_change"], ids=lambda c: c["case"])
def test_suggest_after_change(c):  # FR-29
    item = priced_item(c["goal"], 100.0, None)
    rec, reason = DecisionAgent().suggest_after_change(item, c["change"], c["threshold"])
    assert rec == Recommendation(c["expect"]) and reason


# ---------- PortfolioTrackerAgent ----------

def test_run_saves_item_as_owned(photo, tmp_path):  # FR-21, FR-23, NFR-14
    inventory = Inventory(path=str(tmp_path / "inv.json"), photo_dir=str(tmp_path / "photos"))
    tracker = PortfolioTrackerAgent(inventory, None, None, Settings(path=str(tmp_path / "s.json")))
    item = priced_item("collect", 95.0, 40.0)
    item.photo_path = photo
    state = scan_state(item)
    tracker.run(state)
    saved = inventory.get(item.item_id)
    assert saved.status == ItemStatus.OWNED and saved.value_history[0].value == 95.0
    assert saved.photo_path.startswith(inventory.photo_dir) and os.path.exists(saved.photo_path)
    assert os.path.exists(photo)                                       # the user's original is untouched
    assert os.path.exists(inventory.path)                              # written to disk
    assert state.step_log[-1].agent == "portfolio_tracker"


def test_run_keeps_path_when_photo_missing(tmp_path):
    inventory = Inventory(path=str(tmp_path / "inv.json"), photo_dir=str(tmp_path / "photos"))
    tracker = PortfolioTrackerAgent(inventory, None, None, Settings(path=str(tmp_path / "s.json")))
    item = priced_item("collect", 95.0, 40.0)
    item.photo_path = str(tmp_path / "gone.jpg")
    tracker.run(scan_state(item))
    assert inventory.get(item.item_id).photo_path == str(tmp_path / "gone.jpg")


# ---------- PortfolioTrackerAgent revaluation (step 12) ----------
@todo
def test_revalue_all_adds_history(): ...                          # FR-27
@todo
def test_revalue_all_alerts_past_threshold(): ...                 # FR-28
@todo
def test_revalue_failure_marks_stale(): ...                       # FR-30


# ---------- Real Claude client, tested against a fake API (never the network, NFR-5) ----------

class FakeAnthropic:
    """Stands in for anthropic.Anthropic(): records each messages.create call, fails a set number
    of times, then answers with the given content blocks (like the real SDK's message.content)."""

    def __init__(self, reply_text="", fail_times=0, blocks=None):
        self.calls, self.fail_times = [], fail_times
        self.blocks = blocks if blocks is not None else [SimpleNamespace(type="text", text=reply_text)]
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail_times > 0:
            self.fail_times -= 1
            raise ConnectionError("simulated timeout")
        return SimpleNamespace(content=self.blocks)


def test_claude_client_sends_image_then_prompt(photo):  # FR-2
    api = FakeAnthropic(REPLIES[0])
    assert ClaudeClient(api=api).complete("identify this", photo) == REPLIES[0]
    call = api.calls[0]
    assert call["model"] == "claude-sonnet-5-5" and call["max_tokens"] > 0
    image, text = call["messages"][0]["content"]
    assert image["type"] == "image" and image["source"]["type"] == "base64"
    assert image["source"]["media_type"] == "image/jpeg"
    assert base64.b64decode(image["source"]["data"]) == open(photo, "rb").read()
    assert text == {"type": "text", "text": "identify this"}


def test_claude_client_png_and_text_only(tmp_path):
    png = tmp_path / "card.PNG"
    png.write_bytes(b"\x89PNG fake")
    api = FakeAnthropic("ok")
    ClaudeClient(api=api).complete("look", str(png))
    assert api.calls[0]["messages"][0]["content"][0]["source"]["media_type"] == "image/png"
    ClaudeClient(api=api).complete("no picture")
    assert len(api.calls[1]["messages"][0]["content"]) == 1          # just the text block


def test_claude_client_keeps_only_text_blocks():
    blocks = [SimpleNamespace(type="thinking", thinking="hmm"), SimpleNamespace(type="text", text='{"a": 1}')]
    assert ClaudeClient(api=FakeAnthropic(blocks=blocks)).complete("x") == '{"a": 1}'


def test_claude_client_retries_once(photo):  # FR-31
    api = FakeAnthropic(REPLIES[0], fail_times=1)
    assert ClaudeClient(api=api).complete("identify", photo) == REPLIES[0]
    assert len(api.calls) == 2


def test_claude_client_raises_after_retry(photo):  # FR-32
    api = FakeAnthropic(REPLIES[0], fail_times=5)
    with pytest.raises(LLMError):
        ClaudeClient(api=api).complete("identify", photo)
    assert len(api.calls) == 2                                          # one try + one retry, no more


def test_claude_client_empty_answer_is_an_error():
    with pytest.raises(LLMError):
        ClaudeClient(api=FakeAnthropic("   ")).complete("identify")


def test_claude_client_rejects_other_image_types(tmp_path):
    gif = tmp_path / "x.gif"
    gif.write_bytes(b"GIF89a")
    with pytest.raises(LLMError):
        ClaudeClient(api=FakeAnthropic("ok")).complete("look", str(gif))


def test_real_client_through_the_whole_scan(photo, build_pipeline):  # UC-1 with the real client class
    orch = build_pipeline(REPLIES[:1])
    orch.perception.llm = ClaudeClient(api=FakeAnthropic(REPLIES[0]))
    orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0)
    orch.confirm_identification()
    assert orch.stage.value == "done" and orch.state.item.recommendation == Recommendation.BUY


def test_photo_too_big_is_rejected_before_any_ai_call(tmp_path):  # FR-8
    big = tmp_path / "huge.jpg"
    with open(big, "wb") as f:
        f.truncate(PerceptionAgent.MAX_PHOTO_BYTES + 1)
    assert "too big" in PerceptionAgent.validate_photo(str(big))
