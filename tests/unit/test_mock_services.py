"""Unit + data correctness tests: Comp validation, MockMarketSource, CompsCache, MockLLMClient.
All test data comes from tests/data/ (NFR-17)."""
import json
import os
from datetime import date, datetime, timedelta

import pytest

from model.agents.llm_client import LLMError, MockLLMClient
from model.market.comps_cache import CompsCache
from model.market.mock_source import MockMarketSource
from model.market.source import Comp, CompValidationError, MarketSourceError

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
DOMAINS = ["vintage_clothing", "sports_memorabilia", "plush", "imported_collectibles"]


def load(name):
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)


# ---------- Data correctness (NFR-16) ----------

def test_mock_comps_file_is_valid_for_every_domain():
    data = load("mock_comps.json")
    assert set(data) == set(DOMAINS)
    for domain in DOMAINS:
        comps = [Comp.from_dict(r) for r in data[domain]]   # raises on any bad record
        assert comps, f"{domain} has no comps"


@pytest.mark.parametrize("bad", load("bad_comps.json"), ids=lambda b: b["case"])
def test_bad_comp_records_are_rejected(bad):
    with pytest.raises(CompValidationError):
        Comp.from_dict(bad["record"])


def test_comp_round_trips_through_dict():
    comp = Comp.from_dict(load("mock_comps.json")["plush"][0])
    assert Comp.from_dict(comp.to_dict()) == comp


# ---------- MockMarketSource ----------

def test_mock_source_returns_comps_since_date():  # FR-12 (90-day window input)
    source = MockMarketSource.from_file(os.path.join(DATA, "mock_comps.json"), "vintage_clothing")
    recent = source.search({"brand": "Levi's"}, since=date(2026, 9, 1))
    assert len(recent) == 3                       # the May sale is too old
    assert source.calls == [{"brand": "Levi's"}]


def test_mock_source_down_raises():  # UC-13
    source = MockMarketSource(fail=True)
    with pytest.raises(MarketSourceError):
        source.search({"brand": "Levi's"}, since=date(2026, 1, 1))


# ---------- CompsCache ----------

@pytest.fixture
def cache(tmp_path):
    return CompsCache(directory=str(tmp_path))


@pytest.fixture
def jacket_comps():
    return [Comp.from_dict(r) for r in load("mock_comps.json")["vintage_clothing"]]


def test_put_then_get_exact_query(cache, jacket_comps):  # FR-43
    query = {"brand": "Levi's", "item_type": "jacket", "era": "1980s"}
    cache.put("vintage_clothing", query, jacket_comps)
    comps, stored_at = cache.get("vintage_clothing", query)
    assert comps == jacket_comps
    assert datetime.now() - stored_at < timedelta(minutes=1)


def test_cache_key_ignores_case_and_order(cache, jacket_comps):
    cache.put("vintage_clothing", {"brand": "Levi's", "era": "1980s"}, jacket_comps)
    assert cache.get("vintage_clothing", {"era": "1980S", "brand": "LEVI'S"}) is not None


def test_get_respects_max_age(cache, jacket_comps, monkeypatch):  # NFR-11
    query = {"brand": "Levi's"}
    cache.put("vintage_clothing", query, jacket_comps)
    assert cache.get("vintage_clothing", query, max_age_hours=24) is not None
    # Pretend the entry was stored 25 hours ago.
    path = os.path.join(cache.directory, "vintage_clothing.json")
    with open(path) as f:
        data = json.load(f)
    for entry in data["entries"].values():
        entry["stored_at"] = (datetime.now() - timedelta(hours=25)).isoformat()
    with open(path, "w") as f:
        json.dump(data, f)
    assert cache.get("vintage_clothing", query, max_age_hours=24) is None
    assert cache.get("vintage_clothing", query) is not None    # still there as a fallback


def test_search_finds_closest_entry(cache, jacket_comps):  # FR-41, FR-42
    cache.put("vintage_clothing", {"brand": "Levi's", "item_type": "jacket"}, jacket_comps)
    hit = cache.search("vintage_clothing", {"brand": "Levi's", "item_type": "jacket", "era": "1990s"})
    assert hit is not None and hit[0] == jacket_comps
    assert cache.search("vintage_clothing", {"brand": "Wrangler"}) is None


def test_missing_or_empty_domain_file_is_empty(cache, tmp_path):
    assert cache.get("plush", {"maker": "Ty"}) is None
    (tmp_path / "plush.json").write_text("{}")      # the skeleton's starter file
    assert cache.search("plush", {"maker": "Ty"}) is None


def test_cache_skips_bad_records_on_load(cache, jacket_comps):  # NFR-16
    query = {"brand": "Levi's"}
    cache.put("vintage_clothing", query, jacket_comps)
    path = os.path.join(cache.directory, "vintage_clothing.json")
    with open(path) as f:
        data = json.load(f)
    for entry in data["entries"].values():
        entry["comps"].append(load("bad_comps.json")[2]["record"])   # zero price
    with open(path, "w") as f:
        json.dump(data, f)
    comps, _ = cache.get("vintage_clothing", query)
    assert comps == jacket_comps


# ---------- MockLLMClient ----------

def test_mock_llm_returns_replies_in_order_and_records_calls():
    replies = load("mock_llm_replies.json")
    llm = MockLLMClient(list(replies))
    assert llm.complete("identify", "jacket.jpg") == replies[0]
    assert llm.complete("again") == replies[1]
    assert llm.calls == [("identify", "jacket.jpg"), ("again", None)]


def test_mock_llm_fails_then_recovers():  # FR-31
    llm = MockLLMClient(load("mock_llm_replies.json"), fail_times=1)
    with pytest.raises(LLMError):
        llm.complete("identify")
    assert llm.complete("identify")      # the retry works


def test_mock_llm_out_of_replies_raises():
    with pytest.raises(LLMError):
        MockLLMClient([]).complete("identify")
