"""RevaluationScheduler: runs portfolio revaluation in the background."""
import threading
from typing import Callable

from model.agents.portfolio_tracker import PortfolioTrackerAgent, ValueAlert
from model.settings import RevalSchedule, Settings

AlertCallback = Callable[[list[ValueAlert]], None]


class RevaluationScheduler:
    """Fires revalue_all on the Settings schedule, off the GUI thread. FR-27, FR-37, NFR-3"""

    INTERVALS_S = {RevalSchedule.DAILY: 24 * 3600, RevalSchedule.WEEKLY: 7 * 24 * 3600}

    def __init__(self, tracker: PortfolioTrackerAgent, settings: Settings,
                 on_alerts: AlertCallback | None = None):
        self.tracker = tracker
        self.settings = settings
        self.on_alerts = on_alerts
        self._timer: threading.Timer | None = None

    def start(self) -> None:
        """Schedule the next run; do nothing if the schedule is OFF."""
        pass

    def stop(self) -> None:
        """Cancel any pending run."""
        pass

    def restart(self) -> None:
        """stop() then start(); called after Settings change. UC-12"""
        pass

    def run_now(self) -> None:
        """Revalue immediately in a background thread (Revalue All button). FR-27"""
        pass

    def _run(self) -> None:
        """Call tracker.revalue_all(), pass alerts to on_alerts, schedule the next run."""
        pass
