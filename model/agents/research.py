"""ResearchAgent: estimates market value from recent comparable sales."""
from model.agents.base_agent import Agent
from model.domains.registry import DomainRegistry
from model.item import Item, ValueSource
from model.market.comps_cache import CompsCache
from model.market.source import Comp, MarketSource
from model.pipeline_state import PipelineState


class ResearchAgent(Agent):
    """Queries market sources (its tools), falls back to the cache, estimates value."""

    name = "research"
    LOOKBACK_DAYS = 90     # FR-12
    CACHE_TTL_HOURS = 24   # NFR-11

    def __init__(self, sources: list[MarketSource], cache: CompsCache, registry: DomainRegistry):
        self.sources = sources
        self.cache = cache
        self.registry = registry

    def run(self, state: PipelineState) -> PipelineState:
        """Value state.item, or set state.no_data_reason if no comps. FR-12, FR-13, FR-17"""
        pass

    def value_item(self, item: Item) -> tuple[float, ValueSource, list[Comp]] | None:
        """Shared by scans and revaluation: (value, source, comps) or None. FR-27"""
        pass

    def _gather_comps(self, domain: str, query: dict) -> tuple[list[Comp], ValueSource]:
        """Reuse fresh cache; else ask every source, skipping failures; store results;
        fall back to cache if all sources fail. FR-41, FR-42, FR-43, NFR-11"""
        pass

    @staticmethod
    def estimate(comps: list[Comp], condition_score: float) -> float:
        """Median comp price adjusted by condition. FR-12"""
        pass
