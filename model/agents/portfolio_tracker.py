"""PortfolioTrackerAgent: saves items, revalues the portfolio, raises alerts."""
from dataclasses import dataclass

from model.agents.base_agent import Agent
from model.agents.decision import DecisionAgent
from model.agents.research import ResearchAgent
from model.inventory import Inventory
from model.item import Recommendation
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
        pass

    def revalue_all(self) -> list[ValueAlert]:
        """Revalue every owned item, add history, mark failures stale, return alerts. FR-27 to FR-30"""
        pass
