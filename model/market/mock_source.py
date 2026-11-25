"""MockMarketSource: fixed comps for tests and offline demos. NFR-5"""
from datetime import date

from model.market.source import Comp, MarketSource


class MockMarketSource(MarketSource):
    """Returns preset comps, or raises to simulate an outage (UC-13)."""

    name = "mock"

    def __init__(self, comps: list[Comp] | None = None, fail: bool = False):
        self.comps = comps or []
        self.fail = fail
        self.calls: list[dict] = []

    def search(self, query: dict, since: date) -> list[Comp]:
        """Record the query; raise MarketSourceError if fail, else return comps."""
        pass
