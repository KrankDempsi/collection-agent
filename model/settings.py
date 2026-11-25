"""User settings: revaluation schedule, alert threshold, scan defaults."""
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
        pass

    @classmethod
    def load(cls, path: str = "data/settings.json") -> "Settings":
        """Load settings, or defaults if the file is missing. FR-40"""
        pass

    @staticmethod
    def has_llm_key() -> bool:
        """True if ANTHROPIC_API_KEY is set. Never returns the key. FR-40, NFR-13"""
        pass

    @staticmethod
    def has_market_key() -> bool:
        """True if the market source key (EBAY_APP_ID) is set. FR-40, NFR-13"""
        pass
