"""Item data: what the agents identify, value, and store in the portfolio."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class ItemStatus(Enum):
    """Where an item sits relative to the user's collection (FR-24)."""
    SCANNED = "scanned"
    OWNED = "owned"
    WANTED = "wanted"
    SOLD = "sold"


class Recommendation(Enum):
    """What the DecisionAgent recommends (FR-14, FR-15, FR-19, FR-29)."""
    BUY = "buy"
    PASS = "pass"
    SELL = "sell"
    HOLD = "hold"
    INSUFFICIENT_DATA = "insufficient_data"


class Goal(Enum):
    """What the user wants to do with the item."""
    COLLECT = "collect"
    FLIP = "flip"


class ValueSource(Enum):
    """Where a value came from (FR-20, FR-30, FR-36, FR-42)."""
    LIVE = "live"
    CACHED = "cached"
    USER = "user"
    STALE = "stale"


@dataclass
class ValuePoint:
    """One entry in an item's value history (FR-21, FR-35)."""
    date: datetime
    value: float
    source: ValueSource


@dataclass
class Item:
    """One collectible and everything the agents learned about it."""
    item_id: str
    domain: str
    name: str = ""
    attributes: dict = field(default_factory=dict)
    user_provided_fields: set[str] = field(default_factory=set)   # FR-11
    confidence: float = 0.0
    condition_score: float = 0.0
    authenticity_flags: list[str] = field(default_factory=list)   # FR-52
    estimated_value: float | None = None
    value_source: ValueSource | None = None
    comps_count: int = 0                                          # FR-13
    comps_sources: list[str] = field(default_factory=list)        # FR-13
    asking_price: float | None = None
    goal: Goal = Goal.COLLECT
    value_history: list[ValuePoint] = field(default_factory=list)
    status: ItemStatus = ItemStatus.SCANNED
    photo_path: str = ""
    recommendation: Recommendation | None = None
    reasons: list[str] = field(default_factory=list)              # FR-16

    def record_value(self, value: float, source: ValueSource) -> None:
        """Set the current value and append it to the history with today's date. FR-21, FR-27"""
        pass

    def mark_stale(self) -> None:
        """Keep the last value but mark it stale after a failed revaluation. FR-30"""
        pass

    def latest_change_pct(self) -> float | None:
        """Percent change between the last two history values; None if fewer than two. FR-28"""
        pass

    def to_dict(self) -> dict:
        """Serialize to a JSON-safe dict. FR-23"""
        pass

    @classmethod
    def from_dict(cls, data: dict) -> "Item":
        """Rebuild an Item from to_dict() output. FR-23"""
        pass
