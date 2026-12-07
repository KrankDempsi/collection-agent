"""Demo mode (what `python3 main.py` runs with no API keys): its data must be valid, and a
full fake scan must finish for every hobby. The demo data lives in data/demo/."""
import json
import os
from datetime import date, timedelta

import pytest

from controller.orchestrator import Orchestrator, Stage
from model.agents.decision import DecisionAgent
from model.agents.llm_client import DemoLLMClient
from model.agents.perception import PerceptionAgent
from model.agents.research import ResearchAgent
from model.domains.registry import DomainRegistry
from model.item import Goal
from model.market.comps_cache import CompsCache
from model.market.mock_source import MockMarketSource
from model.market.source import Comp

DEMO = os.path.join(os.path.dirname(__file__), "..", "..", "data", "demo")
DOMAINS = [a.name for a in DomainRegistry().all()]


def demo_pipeline(tmp_path) -> Orchestrator:
    """Built the same way main.py builds it when there are no keys."""
    registry = DomainRegistry()
    llm = DemoLLMClient.from_file(os.path.join(DEMO, "llm_replies.json"))
    source = MockMarketSource.from_demo_file(os.path.join(DEMO, "comps.json"))
    research = ResearchAgent([source], CompsCache(str(tmp_path / "cache")), registry)
    return Orchestrator(PerceptionAgent(llm, registry), research, DecisionAgent(), tracker=None)


def test_demo_has_a_reply_for_every_hobby():
    with open(os.path.join(DEMO, "llm_replies.json")) as f:
        replies = json.load(f)
    assert set(replies) == set(DOMAINS)
    agent = PerceptionAgent(DemoLLMClient(replies), DomainRegistry())
    for domain, reply in replies.items():
        for r in (reply if isinstance(reply, list) else [reply]):
            agent._parse_reply(r)                                   # every demo reply is valid


def test_demo_comps_are_valid_and_recent():  # NFR-16
    source = MockMarketSource.from_demo_file(os.path.join(DEMO, "comps.json"))
    assert source.comps
    for comp in source.comps:
        assert isinstance(comp, Comp)
        assert comp.date >= date.today() - timedelta(days=ResearchAgent.LOOKBACK_DAYS)


def test_demo_llm_answers_for_the_hobby_in_the_prompt():
    registry = DomainRegistry()
    llm = DemoLLMClient.from_file(os.path.join(DEMO, "llm_replies.json"))
    for adapter in registry.all():
        expected = llm.replies_by_domain[adapter.name]
        first = expected[0] if isinstance(expected, list) else expected
        assert llm.complete(PerceptionAgent._fallback_prompt(adapter, None)) == first


def test_match_query_only_returns_matching_titles():
    source = MockMarketSource.from_demo_file(os.path.join(DEMO, "comps.json"))
    found = source.search({"player": "Kobe Bryant"}, since=date.today() - timedelta(days=90))
    assert found and all("kobe" in c.title.lower() for c in found)


def test_match_query_uses_whole_words():
    """Bug caught in step 5: the plush maker "Ty" matched "Type III jacket" and pulled a jacket sale into a plush value."""
    source = MockMarketSource.from_demo_file(os.path.join(DEMO, "comps.json"))
    found = source.search({"maker": "Ty"}, since=date.today() - timedelta(days=90))
    assert found and all("jacket" not in c.title.lower() for c in found)


def test_demo_shows_a_question_for_imported_collectibles(photo, tmp_path):  # so the demo can show UC-2
    orch = demo_pipeline(tmp_path)
    orch.start_scan(photo, "imported_collectibles", Goal.COLLECT)
    assert orch.stage == Stage.CLARIFYING
    orch.submit_clarification("it's a Kokeshi doll")
    assert orch.stage == Stage.CONFIRMING and orch.state.item.name == "Vintage Japanese Kokeshi doll"


def test_demo_reaches_no_data_when_brand_is_changed(photo, tmp_path):  # so the demo can show UC-6
    orch = demo_pipeline(tmp_path)
    orch.start_scan(photo, "vintage_clothing", Goal.FLIP, asking_price=40.0)
    orch.confirm_identification({"brand": "Wrangler"})
    assert orch.stage == Stage.NO_DATA
    orch.submit_manual_value(150.0)
    assert orch.stage == Stage.DONE and orch.state.item.estimated_value == 150.0


@pytest.mark.parametrize("domain", DOMAINS)
def test_full_demo_scan_finishes_for_every_hobby(domain, photo, tmp_path):  # UC-1 + UC-5 path
    orch = demo_pipeline(tmp_path)
    assert orch.start_scan(photo, domain, Goal.FLIP, asking_price=20.0) is None
    if orch.stage == Stage.CLARIFYING:                       # some demo hobbies ask a question first
        orch.submit_clarification("it's a Kokeshi doll")
    assert orch.stage == Stage.CONFIRMING
    orch.confirm_identification()
    item = orch.state.item
    assert orch.stage == Stage.DONE, orch.state.no_data_reason or orch.state.error
    assert item.estimated_value > 0 and item.comps_count >= 2
