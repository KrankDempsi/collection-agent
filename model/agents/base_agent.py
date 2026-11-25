"""Agent: the interface every pipeline agent implements."""
from abc import ABC, abstractmethod

from model.pipeline_state import PipelineState


class Agent(ABC):
    """One step of the pipeline: read the state, act, write results back, log the step."""

    name: str = "agent"

    @abstractmethod
    def run(self, state: PipelineState) -> PipelineState:
        """Do this agent's work, call state.log(...), return the state."""
        pass
