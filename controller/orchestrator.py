"""Orchestrator: runs the scan pipeline as an explicit state machine."""
from enum import Enum
from typing import Callable

from model.agents.decision import DecisionAgent
from model.agents.perception import PerceptionAgent
from model.agents.portfolio_tracker import PortfolioTrackerAgent
from model.agents.research import ResearchAgent
from model.item import Goal
from model.pipeline_state import PipelineState


class Stage(Enum):
    IDLE = "idle"
    PERCEIVING = "perceiving"
    CLARIFYING = "clarifying"     # waiting on the user (UC-2)
    CONFIRMING = "confirming"     # waiting on the user (UC-4)
    RESEARCHING = "researching"
    NO_DATA = "no_data"           # waiting on the user (UC-6)
    DECIDING = "deciding"
    DONE = "done"                 # waiting on Save / Discard (UC-7)
    ERROR = "error"


# Legal transitions. This table IS the statechart in SRS section 3.1.
TRANSITIONS: dict[Stage, set[Stage]] = {
    Stage.IDLE: {Stage.PERCEIVING},
    Stage.PERCEIVING: {Stage.CLARIFYING, Stage.CONFIRMING, Stage.ERROR},
    Stage.CLARIFYING: {Stage.PERCEIVING, Stage.IDLE, Stage.ERROR},
    Stage.CONFIRMING: {Stage.RESEARCHING, Stage.IDLE},
    Stage.RESEARCHING: {Stage.DECIDING, Stage.NO_DATA, Stage.ERROR},
    Stage.NO_DATA: {Stage.DECIDING, Stage.IDLE},
    Stage.DECIDING: {Stage.DONE, Stage.ERROR},
    Stage.DONE: {Stage.IDLE},
    Stage.ERROR: {Stage.IDLE},
}

Listener = Callable[[Stage, PipelineState | None], None]


class Orchestrator:
    """Controller: owns the stage, runs agents, tells views when the stage changes."""

    def __init__(self, perception: PerceptionAgent, research: ResearchAgent,
                 decision: DecisionAgent, tracker: PortfolioTrackerAgent):
        self.perception = perception
        self.research = research
        self.decision = decision
        self.tracker = tracker
        self.stage = Stage.IDLE
        self.state: PipelineState | None = None
        self._listeners: list[Listener] = []

    def add_listener(self, fn: Listener) -> None:
        """Views register to hear stage changes."""
        self._listeners.append(fn)

    def start_scan(self, photo_path: str, domain: str, goal: Goal,
                   asking_price: float | None = None) -> str | None:
        """Validate the photo (return the error and stay IDLE if bad), else
        IDLE -> PERCEIVING and run until the pipeline pauses. FR-1, FR-8, FR-9"""
        if self.stage != Stage.IDLE:
            raise ValueError(f"Can't start a scan while {self.stage.value}")
        error = PerceptionAgent.validate_photo(photo_path)
        if error:
            return error
        self.state = PipelineState(photo_path=photo_path, domain=domain,
                                   goal=goal, asking_price=asking_price)
        self._transition(Stage.PERCEIVING)
        self._run_until_pause()
        return None

    def submit_clarification(self, answer: str) -> None:
        """CLARIFYING -> PERCEIVING with the user's answer. FR-6"""
        pass

    def confirm_identification(self, corrections: dict | None = None) -> None:
        """Apply corrections (marked user-provided), CONFIRMING -> RESEARCHING. FR-10, FR-11"""
        pass

    def submit_manual_value(self, value: float) -> None:
        """Record a user-provided value, NO_DATA -> DECIDING. FR-20"""
        pass

    def save_current_item(self) -> None:
        """Hand the item to the PortfolioTracker, DONE -> IDLE. FR-21"""
        pass

    WAITING_STAGES = {Stage.CLARIFYING, Stage.CONFIRMING, Stage.NO_DATA}

    def cancel(self) -> None:
        """From any waiting stage back to IDLE; nothing saved. FR-32"""
        if self.stage == Stage.IDLE:
            return
        if self.stage not in self.WAITING_STAGES:
            raise ValueError(f"Can't cancel while {self.stage.value}")
        self._transition(Stage.IDLE)
        self.state = None

    def reset(self) -> None:
        """DONE/ERROR -> IDLE."""
        if self.stage not in (Stage.DONE, Stage.ERROR):
            raise ValueError(f"Can't reset while {self.stage.value}")
        self._transition(Stage.IDLE)
        self.state = None

    def _transition(self, new: Stage) -> None:
        """Change stage if TRANSITIONS allows it (else ValueError), log it, notify listeners. FR-53"""
        old = self.stage
        if new not in TRANSITIONS[old]:
            raise ValueError(f"Illegal transition: {old.value} -> {new.value}")
        self.stage = new
        if self.state is not None:
            self.state.log(new.value, "orchestrator", f"{old.value} -> {new.value}")
        for fn in self._listeners:
            fn(new, self.state)

    def _run_until_pause(self) -> None:
        """Advance through agents until a waiting stage, DONE or ERROR.
        Catches LLMError -> ERROR so the app never crashes. FR-32, FR-33"""
        pass
