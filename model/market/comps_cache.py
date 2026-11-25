"""CompsCache: local copy of every comps lookup, one JSON file per domain."""
from datetime import datetime

from model.market.source import Comp


class CompsCache:
    """Backup when sources are down, reuse within 24 h, repeatable tests. FR-41 to FR-43, NFR-11"""

    def __init__(self, directory: str = "data/comps"):
        self.directory = directory

    def get(self, domain: str, query: dict, max_age_hours: float | None = None
            ) -> tuple[list[Comp], datetime] | None:
        """Cached comps for this exact query and when they were stored.

        None if missing, or older than max_age_hours when given. NFR-11
        """
        pass

    def put(self, domain: str, query: dict, comps: list[Comp]) -> None:
        """Store comps for this query with the current time. FR-43"""
        pass

    def search(self, domain: str, query: dict) -> tuple[list[Comp], datetime] | None:
        """Best cached match for a query with no exact entry (fallback). FR-41, FR-42"""
        pass

    def _key(self, query: dict) -> str:
        """Stable key for a query (sorted, lowercased values)."""
        pass
