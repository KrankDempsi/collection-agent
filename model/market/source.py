"""MarketSource: a tool the ResearchAgent calls for recent sales prices."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


class CompValidationError(ValueError):
    """A comps record is missing fields or has impossible values. NFR-16"""


@dataclass
class Comp:
    """One comparable sale or listing."""
    title: str
    price: float
    date: date
    source: str
    url: str = ""

    def to_dict(self) -> dict:
        return {"title": self.title, "price": self.price, "date": self.date.isoformat(),
                "source": self.source, "url": self.url}

    @classmethod
    def from_dict(cls, data: dict) -> "Comp":
        """Build a Comp, rejecting bad records instead of silently using them. NFR-16"""
        missing = [k for k in ("title", "price", "date", "source") if not data.get(k)]
        if missing:
            raise CompValidationError(f"missing {', '.join(missing)}")
        try:
            price = float(data["price"])
        except (TypeError, ValueError):
            raise CompValidationError(f"price is not a number: {data['price']!r}")
        if price <= 0:
            raise CompValidationError(f"price must be positive: {price}")
        try:
            sold = date.fromisoformat(str(data["date"]))
        except ValueError:
            raise CompValidationError(f"bad date: {data['date']!r}")
        return cls(str(data["title"]), price, sold, str(data["source"]), str(data.get("url", "")))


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
