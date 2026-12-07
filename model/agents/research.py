"""ResearchAgent: estimates market value from recent comparable sales."""
from datetime import date, timedelta
from statistics import median
from typing import Callable

from model.agents.base_agent import Agent
from model.domains.registry import DomainRegistry
from model.item import Item, ValueSource
from model.market.comps_cache import CompsCache
from model.market.source import Comp, MarketSource, MarketSourceError
from model.pipeline_state import PipelineState


class ResearchAgent(Agent):
    """Queries market sources (its tools), falls back to the cache, estimates value."""

    name = "research"
    LOOKBACK_DAYS = 90     # FR-12
    CACHE_TTL_HOURS = 24   # NFR-11

    def __init__(self, sources: list[MarketSource], cache: CompsCache, registry: DomainRegistry,
                 today: Callable[[], date] = date.today):
        self.sources = sources
        self.cache = cache
        self.registry = registry
        self.today = today     # injectable so tests give the same answer every day (NFR-6)

    def run(self, state: PipelineState) -> PipelineState:
        """Value state.item, or set state.no_data_reason if no comps. FR-12, FR-13, FR-17"""
        item = state.item
        result = self.value_item(item)
        if result is None:
            state.no_data_reason = f"No sales from the last {self.LOOKBACK_DAYS} days matched {item.name}."
            state.log("researching", self.name, "no comps found")
            return state
        value, source, comps = result
        item.record_value(value, source)
        item.comps_count = len(comps)
        item.comps_sources = sorted({c.source for c in comps})
        state.log("researching", self.name, f"${value:,.2f} from {len(comps)} comps ({source.value})")
        return state

    def value_item(self, item: Item) -> tuple[float, ValueSource, list[Comp]] | None:
        """Shared by scans and revaluation: (value, source, comps) or None. FR-27"""
        adapter = self.registry.get(item.domain)
        query = adapter.build_query(item.attributes) or self._fallback_query(adapter, item)
        comps, source = self._recent(*self._gather_comps(item.domain, query))
        if not comps:
            broader = adapter.broaden_query(query)        # FR-17: one broader retry
            if broader:
                comps, source = self._recent(*self._gather_comps(item.domain, broader))
        if not comps:
            return None                                    # FR-18: never invent a value
        return self.estimate(comps, item.condition_score), source, comps

    def _gather_comps(self, domain: str, query: dict) -> tuple[list[Comp], ValueSource]:
        """Reuse fresh cache; else ask every source, skipping failures; store results;
        fall back to cache if all sources fail. FR-41, FR-42, FR-43, NFR-11"""
        fresh = self.cache.get(domain, query, max_age_hours=self.CACHE_TTL_HOURS)
        if fresh and fresh[0]:
            return fresh[0], ValueSource.LIVE
        since = self.today() - timedelta(days=self.LOOKBACK_DAYS)
        comps = []
        for source in self.sources:
            try:
                comps += source.search(query, since)
            except MarketSourceError:
                continue                                   # FR-41: skip it, keep going
        if comps:
            self.cache.put(domain, query, comps)           # FR-43
            return comps, ValueSource.LIVE
        cached = self.cache.search(domain, query)          # FR-17 / FR-42: then the cache
        if cached and cached[0]:
            return cached[0], ValueSource.CACHED
        return [], ValueSource.LIVE

    def _recent(self, comps: list[Comp], source: ValueSource) -> tuple[list[Comp], ValueSource]:
        """Keep only comps from the last LOOKBACK_DAYS. FR-12"""
        since = self.today() - timedelta(days=self.LOOKBACK_DAYS)
        return [c for c in comps if c.date >= since], source

    @staticmethod
    def estimate(comps: list[Comp], condition_score: float) -> float:
        """Median comp price adjusted by condition. FR-12

        Condition 1.0 keeps the full median; 0.0 halves it.
        """
        multiplier = 0.5 + 0.5 * max(0.0, min(1.0, condition_score))
        return round(median(c.price for c in comps) * multiplier, 2)

    @staticmethod
    def _fallback_query(adapter, item: Item) -> dict:
        """Backup search when the adapter's query comes back empty (e.g. the AI gave no usable details)."""
        query = {k: v for k, v in item.attributes.items() if k in adapter.attribute_keys and v}
        return query or {"name": item.name}
