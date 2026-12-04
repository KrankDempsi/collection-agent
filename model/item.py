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

    def to_dict(self) -> dict:
        return {"date": self.date.isoformat(), "value": self.value, "source": self.source.value}

    @classmethod
    def from_dict(cls, data: dict) -> "ValuePoint":
        return cls(datetime.fromisoformat(data["date"]), float(data["value"]), ValueSource(data["source"]))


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
        self.estimated_value = value
        self.value_source = source
        self.value_history.append(ValuePoint(datetime.now(), value, source))

    def mark_stale(self) -> None:
        """Keep the last value but mark it stale after a failed revaluation. FR-30"""
        if self.estimated_value is not None:
            self.value_source = ValueSource.STALE

    def latest_change_pct(self) -> float | None:
        """Percent change between the last two history values; None if fewer than two. FR-28"""
        if len(self.value_history) < 2:
            return None
        old, new = self.value_history[-2].value, self.value_history[-1].value
        if old == 0:
            return None
        return (new - old) / old * 100

    def to_dict(self) -> dict:
        """Serialize to a JSON-safe dict. FR-23"""
        return {
            "item_id": self.item_id,
            "domain": self.domain,
            "name": self.name,
            "attributes": self.attributes,
            "user_provided_fields": sorted(self.user_provided_fields),
            "confidence": self.confidence,
            "condition_score": self.condition_score,
            "authenticity_flags": self.authenticity_flags,
            "estimated_value": self.estimated_value,
            "value_source": self.value_source.value if self.value_source else None,
            "comps_count": self.comps_count,
            "comps_sources": self.comps_sources,
            "asking_price": self.asking_price,
            "goal": self.goal.value,
            "value_history": [p.to_dict() for p in self.value_history],
            "status": self.status.value,
            "photo_path": self.photo_path,
            "recommendation": self.recommendation.value if self.recommendation else None,
            "reasons": self.reasons,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Item":
        """Rebuild an Item from to_dict() output. FR-23"""
        return cls(
            item_id=data["item_id"],
            domain=data["domain"],
            name=data.get("name", ""),
            attributes=data.get("attributes", {}),
            user_provided_fields=set(data.get("user_provided_fields", [])),
            confidence=data.get("confidence", 0.0),
            condition_score=data.get("condition_score", 0.0),
            authenticity_flags=data.get("authenticity_flags", []),
            estimated_value=data.get("estimated_value"),
            value_source=ValueSource(data["value_source"]) if data.get("value_source") else None,
            comps_count=data.get("comps_count", 0),
            comps_sources=data.get("comps_sources", []),
            asking_price=data.get("asking_price"),
            goal=Goal(data.get("goal", Goal.COLLECT.value)),
            value_history=[ValuePoint.from_dict(p) for p in data.get("value_history", [])],
            status=ItemStatus(data.get("status", ItemStatus.SCANNED.value)),
            photo_path=data.get("photo_path", ""),
            recommendation=Recommendation(data["recommendation"]) if data.get("recommendation") else None,
            reasons=data.get("reasons", []),
        )