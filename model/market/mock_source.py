"""MockMarketSource: fixed comps for tests and offline demos. NFR-5"""
import json
from datetime import date

from model.market.source import Comp, MarketSource, MarketSourceError


class MockMarketSource(MarketSource):
    """Returns preset comps, or raises to simulate an outage (UC-13)."""

    name = "mock"

    def __init__(self, comps: list[Comp] | None = None, fail: bool = False):
        self.comps = comps or []
        self.fail = fail
        self.calls: list[dict] = []

    @classmethod
    def from_file(cls, path: str, domain: str, fail: bool = False) -> "MockMarketSource":
        """Load one domain's comps from a test data file; bad records raise. NFR-16, NFR-17"""
        with open(path) as f:
            records = json.load(f)[domain]
        return cls([Comp.from_dict(r) for r in records], fail=fail)

    def search(self, query: dict, since: date) -> list[Comp]:
        """Record the query; raise MarketSourceError if fail, else return comps since that date."""
        self.calls.append(query)
        if self.fail:
            raise MarketSourceError("mock source is down")
        return [c for c in self.comps if c.date >= since]
