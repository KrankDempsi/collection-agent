"""MockMarketSource: fixed comps for tests and offline demos. NFR-5"""
import json
import re
from datetime import date, timedelta

from model.market.source import Comp, MarketSource, MarketSourceError


class MockMarketSource(MarketSource):
    """Returns preset comps, or raises to simulate an outage (UC-13).

    match_query=True makes it behave like a real search: only comps whose title
    contains one of the query's values come back (used by demo mode).
    """

    name = "mock"

    def __init__(self, comps: list[Comp] | None = None, fail: bool = False, match_query: bool = False):
        self.comps = comps or []
        self.fail = fail
        self.match_query = match_query
        self.calls: list[dict] = []

    @classmethod
    def from_demo_file(cls, path: str) -> "MockMarketSource":
        """Demo comps stored as 'days_ago' so the demo never goes stale."""
        with open(path) as f:
            records = json.load(f)
        today = date.today()
        comps = []
        for r in records:
            r = dict(r, date=(today - timedelta(days=r.pop("days_ago"))).isoformat())
            comps.append(Comp.from_dict(r))
        return cls(comps, match_query=True)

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
        found = [c for c in self.comps if c.date >= since]
        if self.match_query:
            # The query's first value is the main identifier (brand, player, maker, country);
            # a sale only matches if it names it, as a whole word ("Ty" must not match "Type III").
            values = [str(v).lower() for v in query.values() if v]
            if values:
                main = re.compile(rf"\b{re.escape(values[0])}\b")
                found = [c for c in found if main.search(c.title.lower())]
        return found
