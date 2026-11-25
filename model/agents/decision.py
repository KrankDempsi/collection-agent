"""DecisionAgent: recommends BUY / PASS / SELL / HOLD / INSUFFICIENT_DATA."""
from model.agents.base_agent import Agent
from model.item import Goal, Item, Recommendation
from model.pipeline_state import PipelineState


class DecisionAgent(Agent):
    """Rule-based so the same input always gives the same answer. NFR-6"""

    name = "decision"
    FLIP_MARGIN = 0.25   # FR-14

    def run(self, state: PipelineState) -> PipelineState:
        """Set state.item.recommendation and reasons. FR-14 to FR-16, FR-19"""
        pass

    def decide(self, item: Item, goal: Goal) -> tuple[Recommendation, list[str]]:
        """FLIP: BUY if margin >= 25% else PASS. COLLECT: BUY if price <= value,
        PASS if above, HOLD if no price. No value: INSUFFICIENT_DATA.
        Reasons list value, price, margin, condition, authenticity flags, goal. FR-14 to FR-16, FR-19"""
        pass

    def suggest_after_change(self, item: Item, change_pct: float, threshold_pct: float
                             ) -> tuple[Recommendation, str]:
        """For revaluation alerts: SELL if value rose past threshold and goal is FLIP, else HOLD. FR-29"""
        pass
