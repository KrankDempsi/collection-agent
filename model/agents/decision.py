"""DecisionAgent: recommends BUY / PASS / SELL / HOLD / INSUFFICIENT_DATA."""
from model.agents.base_agent import Agent
from model.item import Goal, Item, Recommendation, ValueSource
from model.pipeline_state import PipelineState


class DecisionAgent(Agent):
    """Rule-based so the same input always gives the same answer. NFR-6"""

    name = "decision"
    FLIP_MARGIN = 0.25   # FR-14

    def run(self, state: PipelineState) -> PipelineState:
        """Set state.item.recommendation and reasons. FR-14 to FR-16, FR-19"""
        item = state.item
        item.recommendation, item.reasons = self.decide(item, item.goal)
        state.log("deciding", self.name, f"{item.recommendation.value.upper()}: {item.reasons[0]}")
        return state

    def decide(self, item: Item, goal: Goal) -> tuple[Recommendation, list[str]]:
        """FLIP: BUY if margin >= 25% else PASS. COLLECT: BUY if price <= value,
        PASS if above, HOLD if no price. No value: INSUFFICIENT_DATA.
        Reasons list value, price, margin, condition, authenticity flags, goal. FR-14 to FR-16, FR-19"""
        value, price = item.estimated_value, item.asking_price

        # FR-19: never guess. Say exactly what's missing.
        if value is None:
            return Recommendation.INSUFFICIENT_DATA, ["No market value was found for this item, so there's nothing to compare against."]
        if goal == Goal.FLIP and price is None:
            return Recommendation.INSUFFICIENT_DATA, ["Flipping needs an asking price to work out the profit. Enter one and scan again."]

        if goal == Goal.FLIP:
            margin = (value - price) / price
            rec = Recommendation.BUY if round(margin, 6) >= self.FLIP_MARGIN else Recommendation.PASS
            headline = (f"Profit margin is {margin:.0%}, "
                        f"{'at or above' if rec == Recommendation.BUY else 'below'} the {self.FLIP_MARGIN:.0%} needed to flip.")
        elif price is None:
            rec = Recommendation.HOLD
            headline = "No asking price given, so this is a value check: keep it if you own it."
        else:
            rec = Recommendation.BUY if price <= value else Recommendation.PASS
            headline = (f"The asking price is {'at or below' if rec == Recommendation.BUY else 'above'} "
                        "what it's worth.")

        entered = " (entered by you, no sales data)" if item.value_source == ValueSource.USER else ""
        reasons = [headline, f"Estimated value: ${value:,.2f}{entered}"]
        if price is not None:
            reasons.append(f"Asking price: ${price:,.2f}")
        reasons.append(f"Condition: {item.condition_score:.0%}")
        reasons += [f"Authenticity warning: {flag}" for flag in item.authenticity_flags]   # FR-52
        reasons.append(f"Goal: {goal.value}")
        return rec, reasons

    def suggest_after_change(self, item: Item, change_pct: float, threshold_pct: float
                             ) -> tuple[Recommendation, str]:
        """For revaluation alerts: SELL if value rose past threshold and goal is FLIP, else HOLD. FR-29"""
        if item.goal == Goal.FLIP and change_pct > threshold_pct:
            return Recommendation.SELL, f"Value rose {change_pct:.0f}%, past your {threshold_pct:.0f}% alert. Good time to sell."
        direction = "rose" if change_pct > 0 else "fell"
        return Recommendation.HOLD, f"Value {direction} {abs(change_pct):.0f}%. Holding is the default unless you're flipping and it rose."
