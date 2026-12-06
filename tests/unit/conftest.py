"""Shared test helpers: a fake photo and a fully mocked scan pipeline. Data from tests/data/ (NFR-17)."""
import json
import os
from datetime import date

import pytest

from controller.orchestrator import Orchestrator
from model.agents.decision import DecisionAgent
from model.agents.llm_client import MockLLMClient
from model.agents.perception import PerceptionAgent
from model.agents.research import ResearchAgent
from model.domains.registry import DomainRegistry
from model.market.comps_cache import CompsCache
from model.market.mock_source import MockMarketSource

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
TODAY = date(2026, 12, 1)   # fixed "today" so date-based results never change (NFR-6)


def load_data(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)


@pytest.fixture
def photo(tmp_path):
    """A small file with a .jpg name; enough to pass the photo check."""
    path = tmp_path / "jacket.jpg"
    path.write_bytes(b"\xff\xd8\xff fake jpeg bytes")
    return str(path)


@pytest.fixture
def build_pipeline(tmp_path):
    """Build a mocked Orchestrator. Pass AI replies, and optionally sources or AI failures."""
    def build(replies, sources=None, llm_fail_times=0, domain="vintage_clothing"):
        registry = DomainRegistry()
        llm = MockLLMClient(list(replies), fail_times=llm_fail_times)
        if sources is None:
            sources = [MockMarketSource.from_file(os.path.join(DATA, "mock_comps.json"), domain)]
        research = ResearchAgent(sources, CompsCache(str(tmp_path / "cache")), registry, today=lambda: TODAY)
        return Orchestrator(PerceptionAgent(llm, registry), research, DecisionAgent(), tracker=None)
    return build
