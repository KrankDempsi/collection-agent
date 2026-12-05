"""Domain registry: the one place a new domain is listed. FR-44, FR-45"""
from model.domains.adapter import DomainAdapter
from model.domains.imported_collectibles import ImportedCollectiblesAdapter
from model.domains.plush import PlushAdapter
from model.domains.sports_memorabilia import SportsMemorabiliaAdapter
from model.domains.vintage_clothing import VintageClothingAdapter

# To add a domain: write the adapter, add an empty data/comps/<name>.json, add it here.
ADAPTER_CLASSES: list[type[DomainAdapter]] = [
    VintageClothingAdapter,
    SportsMemorabiliaAdapter,
    PlushAdapter,
    ImportedCollectiblesAdapter,
]


class DomainRegistry:
    """Looks up adapters by name for agents and views."""

    def __init__(self, classes: list[type[DomainAdapter]] = ADAPTER_CLASSES):
        self._adapters: dict[str, DomainAdapter] = {}
        for cls in classes:
            adapter = cls()
            if adapter.name in self._adapters:
                raise ValueError(f"Two adapters named {adapter.name}")
            self._adapters[adapter.name] = adapter

    def get(self, name: str) -> DomainAdapter:
        """Adapter for a domain; KeyError if unknown."""
        return self._adapters[name]

    def all(self) -> list[DomainAdapter]:
        """Every registered adapter, in registry order. FR-45, FR-46"""
        return list(self._adapters.values())
