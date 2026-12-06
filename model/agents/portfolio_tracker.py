"""PortfolioTrackerAgent: saves items, revalues the portfolio, raises alerts."""
import os
import shutil
from dataclasses import dataclass

from model.agents.base_agent import Agent
from model.agents.decision import DecisionAgent
from model.agents.research import ResearchAgent
from model.inventory import Inventory
from model.item import ItemStatus, Recommendation
from model.pipeline_state import PipelineState
from model.settings import Settings


@dataclass
class ValueAlert:
    """An item whose value moved more than the alert threshold. FR-28"""
    item_id: str
    item_name: str
    old_value: float
    new_value: float
    change_pct: float
    suggestion: Recommendation
    reason: str


class PortfolioTrackerAgent(Agent):
    """Long-term memory of the system: the saved portfolio and its value history."""

    name = "portfolio_tracker"

    def __init__(self, inventory: Inventory, research: ResearchAgent,
                 decision: DecisionAgent, settings: Settings):
        self.inventory = inventory
        self.research = research
        self.decision = decision
        self.settings = settings

    def run(self, state: PipelineState) -> PipelineState:
        """Save state.item as OWNED with its first value point; copy the photo. FR-21, FR-23"""
        item = state.item
        item.status = ItemStatus.OWNED
        item.photo_path = self._store_photo(item)
        self.inventory.add(item)
        self.inventory.save()
        state.log("done", self.name, f"saved {item.name} to the collection")
        return state

    def _store_photo(self, item) -> str:
        """Copy the photo into the app's own folder, so deleting the item later never
        touches the user's original (NFR-14). Keeps the old path if the copy fails."""
        if not item.photo_path or not os.path.isfile(item.photo_path):
            return item.photo_path
        os.makedirs(self.inventory.photo_dir, exist_ok=True)
        ext = os.path.splitext(item.photo_path)[1].lower()
        stored = os.path.join(self.inventory.photo_dir, f"{item.item_id}{ext}")
        try:
            shutil.copy2(item.photo_path, stored)
        except OSError:
            return item.photo_path
        return stored

    def revalue_all(self) -> list[ValueAlert]:
        """Revalue every owned item, add history, mark failures stale, return alerts. FR-27 to FR-30"""
        pass
