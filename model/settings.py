"""User settings: revaluation schedule, alert threshold, scan defaults."""
import json
import os
from dataclasses import dataclass
from enum import Enum

from model.item import Goal


class RevalSchedule(Enum):
    """How often the portfolio is revalued automatically. FR-37"""
    OFF = "off"
    DAILY = "daily"
    WEEKLY = "weekly"


@dataclass
class Settings:
    """Persistent user settings. FR-37 to FR-40"""
    schedule: RevalSchedule = RevalSchedule.WEEKLY
    alert_threshold_pct: float = 20.0        # FR-28, FR-38
    default_domain: str = "vintage_clothing"  # FR-39
    default_goal: Goal = Goal.COLLECT         # FR-39
    path: str = "data/settings.json"

    def save(self) -> None:
        """Write settings to self.path. FR-40"""
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w") as f:
            json.dump({
                "schedule": self.schedule.value,
                "alert_threshold_pct": self.alert_threshold_pct,
                "default_domain": self.default_domain,
                "default_goal": self.default_goal.value,
            }, f, indent=2)

    @classmethod
    def load(cls, path: str = "data/settings.json") -> "Settings":
        """Load settings, or defaults if the file is missing. FR-40"""
        if not os.path.exists(path):
            return cls(path=path)
        with open(path) as f:
            data = json.load(f)
        return cls(
            schedule=RevalSchedule(data.get("schedule", RevalSchedule.WEEKLY.value)),
            alert_threshold_pct=float(data.get("alert_threshold_pct", 20.0)),
            default_domain=data.get("default_domain", "vintage_clothing"),
            default_goal=Goal(data.get("default_goal", Goal.COLLECT.value)),
            path=path,
        )

    @staticmethod
    def has_llm_key() -> bool:
        """True if ANTHROPIC_API_KEY is set. Never returns the key. FR-40, NFR-13"""
        return bool(os.getenv("ANTHROPIC_API_KEY"))

    @staticmethod
    def has_market_key() -> bool:
        """True if the market source key (EBAY_APP_ID) is set. FR-40, NFR-13"""
        return bool(os.getenv("EBAY_APP_ID"))