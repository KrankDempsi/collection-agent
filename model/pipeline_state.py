"""PipelineState: the object passed from agent to agent during one scan."""
from dataclasses import dataclass, field
from datetime import datetime

from model.item import Goal, Item


@dataclass
class StepLogEntry:
    """One line of the scan's step log. FR-53, NFR-8"""
    time: datetime
    stage: str
    agent: str
    result: str


@dataclass
class PipelineState:
    """Everything known about the scan in progress."""
    photo_path: str
    domain: str
    goal: Goal
    asking_price: float | None = None
    item: Item | None = None
    clarification_question: str | None = None
    user_answer: str | None = None
    clarification_count: int = 0       # FR-7
    no_data_reason: str | None = None  # FR-19
    error: str | None = None           # FR-32
    step_log: list[StepLogEntry] = field(default_factory=list)

    def log(self, stage: str, agent: str, result: str) -> None:
        """Append a timestamped entry to step_log. FR-53"""
        self.step_log.append(StepLogEntry(datetime.now(), stage, agent, result))
