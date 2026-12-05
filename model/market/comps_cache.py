"""CompsCache: local copy of every comps lookup, one JSON file per domain."""
import json
import os
from datetime import datetime, timedelta

from model.market.source import Comp, CompValidationError


class CompsCache:
    """Backup when sources are down, reuse within 24 h, repeatable tests. FR-41 to FR-43, NFR-11

    File layout, data/comps/<domain>.json:
        {"entries": {"<query key>": {"query": {...}, "stored_at": "ISO time", "comps": [...]}}}
    """

    def __init__(self, directory: str = "data/comps"):
        self.directory = directory

    def get(self, domain: str, query: dict, max_age_hours: float | None = None
            ) -> tuple[list[Comp], datetime] | None:
        """Cached comps for this exact query and when they were stored.

        None if missing, or older than max_age_hours when given. NFR-11
        """
        entry = self._load(domain).get(self._key(query))
        if entry is None:
            return None
        stored_at = datetime.fromisoformat(entry["stored_at"])
        if max_age_hours is not None and datetime.now() - stored_at > timedelta(hours=max_age_hours):
            return None
        return self._valid_comps(entry["comps"]), stored_at

    def put(self, domain: str, query: dict, comps: list[Comp]) -> None:
        """Store comps for this query with the current time. FR-43"""
        entries = self._load(domain)
        entries[self._key(query)] = {
            "query": query,
            "stored_at": datetime.now().isoformat(),
            "comps": [c.to_dict() for c in comps],
        }
        os.makedirs(self.directory, exist_ok=True)
        with open(self._path(domain), "w") as f:
            json.dump({"entries": entries}, f, indent=2)

    def search(self, domain: str, query: dict) -> tuple[list[Comp], datetime] | None:
        """Best cached match for a query with no exact entry (fallback). FR-41, FR-42

        Picks the stored entry sharing the most query fields (same key, same value,
        case-insensitive). Needs at least one shared field.
        """
        exact = self.get(domain, query)
        if exact:
            return exact
        wanted = {k: str(v).lower() for k, v in query.items()}
        best, best_score = None, 0
        for entry in self._load(domain).values():
            stored = {k: str(v).lower() for k, v in entry["query"].items()}
            score = sum(1 for k, v in wanted.items() if stored.get(k) == v)
            if score > best_score:
                best, best_score = entry, score
        if best is None:
            return None
        return self._valid_comps(best["comps"]), datetime.fromisoformat(best["stored_at"])

    def _key(self, query: dict) -> str:
        """Stable key for a query (sorted, lowercased values)."""
        return json.dumps({k: str(v).lower() for k, v in sorted(query.items())}, sort_keys=True)

    def _path(self, domain: str) -> str:
        return os.path.join(self.directory, f"{domain}.json")

    def _load(self, domain: str) -> dict:
        """The domain's entries; empty if the file is missing or has none yet."""
        path = self._path(domain)
        if not os.path.exists(path):
            return {}
        with open(path) as f:
            return json.load(f).get("entries", {})

    @staticmethod
    def _valid_comps(records: list[dict]) -> list[Comp]:
        """Skip records that fail validation so bad data is never used. NFR-16"""
        comps = []
        for r in records:
            try:
                comps.append(Comp.from_dict(r))
            except CompValidationError:
                continue
        return comps
