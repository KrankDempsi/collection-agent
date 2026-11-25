"""MarketSource: a tool the ResearchAgent calls for recent sales prices."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


@dataclass
class Comp:
    """One comparable sale or listing."""
    title: str
    price: float
    date: date
    source: str
    url: str = ""


class MarketSourceError(Exception):
    """A source failed, timed out, or hit its rate limit. UC-13"""


class MarketSource(ABC):
    """Anything that can return comps for a search query."""

    name: str = "source"

    @abstractmethod
    def search(self, query: dict, since: date) -> list[Comp]:
        """Return comps matching query dated on or after since.

        Raises MarketSourceError on failure. FR-41
        """
        pass
