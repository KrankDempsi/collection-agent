"""Live web prices (step 11): ClaudeWebSource tested against a fake API, never the network (NFR-5).
Answer texts come from tests/data/web_price_replies.json (NFR-17)."""
import json
import os
from datetime import date
from types import SimpleNamespace

import pytest

from model.agents.research import ResearchAgent
from model.domains.registry import DomainRegistry
from model.item import Item, ValueSource
from model.market.claude_web_source import ClaudeWebSource
from model.market.comps_cache import CompsCache
from model.market.source import MarketSourceError
from tests.unit.conftest import TODAY, load_data

REPLIES = load_data("web_price_replies.json")
SINCE = date(2026, 9, 2)                     # 90 days before the fixed test day
QUERY = {"brand": "Levi's", "item_type": "jacket", "era": "1980s"}


class FakeWebAPI:
    """Mimics messages.create with the web search tool: search blocks, then a text answer.
    `stop_reasons` lets a test make the first response pause (pause_turn)."""

    def __init__(self, answer="", stop_reasons=("end_turn",), fail=False):
        self.answer, self.stop_reasons, self.fail, self.calls = answer, list(stop_reasons), fail, []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise ConnectionError("simulated outage")
        stop = self.stop_reasons.pop(0) if self.stop_reasons else "end_turn"
        blocks = [SimpleNamespace(type="server_tool_use", name="web_search", input={"query": "levis trucker sold"}),
                  SimpleNamespace(type="web_search_tool_result", content=[])]
        if stop != "pause_turn":
            blocks.append(SimpleNamespace(type="text", text=self.answer, citations=None))
        return SimpleNamespace(content=blocks, stop_reason=stop)


def test_sends_web_search_tool_with_a_cap():
    api = FakeWebAPI(REPLIES["good"])
    ClaudeWebSource(api=api, max_searches=3).search(QUERY, SINCE)
    call = api.calls[0]
    assert call["tools"] == [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]
    assert call["model"] == "claude-sonnet-5-5"
    prompt = call["messages"][0]["content"]
    assert "Levi's jacket 1980s" in prompt and "2026-09-02" in prompt and "JSON" in prompt


def test_parses_comps_and_labels_them_web():  # FR-12, FR-13
    comps = ClaudeWebSource(api=FakeWebAPI(REPLIES["good"])).search(QUERY, SINCE)
    assert [c.price for c in comps] == [98.0, 115.5, 82.0]
    assert {c.source for c in comps} == {"web"} and comps[0].url.startswith("https://")


def test_bad_and_old_records_are_dropped():  # NFR-16, FR-12
    comps = ClaudeWebSource(api=FakeWebAPI(REPLIES["mixed"])).search(QUERY, SINCE)
    assert [c.title for c in comps] == ["Good sale"]


def test_nothing_found_is_an_empty_list():  # leads to No price data, never an invented value (FR-18)
    assert ClaudeWebSource(api=FakeWebAPI(REPLIES["empty"])).search(QUERY, SINCE) == []


@pytest.mark.parametrize("key", ["no_list", "broken_json"])
def test_unreadable_answer_is_a_source_error(key):  # UC-13
    with pytest.raises(MarketSourceError):
        ClaudeWebSource(api=FakeWebAPI(REPLIES[key])).search(QUERY, SINCE)


def test_api_failure_is_a_source_error():  # UC-13
    with pytest.raises(MarketSourceError):
        ClaudeWebSource(api=FakeWebAPI(fail=True)).search(QUERY, SINCE)


def test_pause_turn_is_continued():
    api = FakeWebAPI(REPLIES["good"], stop_reasons=["pause_turn", "end_turn"])
    comps = ClaudeWebSource(api=api).search(QUERY, SINCE)
    assert len(comps) == 3 and len(api.calls) == 2
    assert api.calls[1]["messages"][1]["role"] == "assistant"        # paused content sent back


def test_research_agent_prices_an_item_from_the_web(tmp_path):  # the whole live path, offline
    item = Item(item_id="j1", domain="vintage_clothing", name="Levi's jacket", condition_score=1.0,
                attributes=dict(QUERY))
    agent = ResearchAgent([ClaudeWebSource(api=FakeWebAPI(REPLIES["good"]))],
                          CompsCache(str(tmp_path / "cache")), DomainRegistry(), today=lambda: TODAY)
    value, source, comps = agent.value_item(item)
    assert value == 98.0 and source == ValueSource.LIVE and len(comps) == 3      # median of 82, 98, 115.5


def test_web_down_falls_back_to_cache(tmp_path):  # FR-41, FR-42
    cache = CompsCache(str(tmp_path / "cache"))
    item = Item(item_id="j1", domain="vintage_clothing", name="Levi's jacket", condition_score=1.0,
                attributes=dict(QUERY))
    ResearchAgent([ClaudeWebSource(api=FakeWebAPI(REPLIES["good"]))], cache, DomainRegistry(),
                  today=lambda: TODAY).value_item(item)                          # fills the cache
    # Make the cached lookup old: too old to reuse (24 h), still usable as a fallback when the web fails.
    path = os.path.join(cache.directory, "vintage_clothing.json")
    data = json.load(open(path))
    for e in data["entries"].values():
        e["stored_at"] = "2026-11-29T00:00:00"
    json.dump(data, open(path, "w"))
    value, source, _ = ResearchAgent([ClaudeWebSource(api=FakeWebAPI(fail=True))], cache, DomainRegistry(),
                                     today=lambda: TODAY).value_item(item)
    assert value == 98.0 and source == ValueSource.CACHED
