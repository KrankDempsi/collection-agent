"""PerceptionAgent: identifies an item from a photo."""
from model.agents.base_agent import Agent
from model.agents.llm_client import LLMClient
from model.domains.registry import DomainRegistry
from model.pipeline_state import PipelineState


class PerceptionAgent(Agent):
    """Uses the LLM with vision and the domain's prompt to identify the item."""

    name = "perception"
    CONFIDENCE_THRESHOLD = 0.70   # FR-5
    MAX_CLARIFICATIONS = 2        # FR-7
    ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png")  # FR-8

    def __init__(self, llm: LLMClient, registry: DomainRegistry):
        self.llm = llm
        self.registry = registry

    @staticmethod
    def validate_photo(photo_path: str) -> str | None:
        """Plain-language error if the photo is missing, wrong type or unreadable; else None. FR-8, FR-9"""
        pass

    def run(self, state: PipelineState) -> PipelineState:
        """Create or update state.item: name, attributes, confidence, condition,
        authenticity flags. Includes state.user_answer when re-running. FR-2, FR-3, FR-6, FR-52"""
        pass

    def needs_clarification(self, state: PipelineState) -> bool:
        """True when confidence is below CONFIDENCE_THRESHOLD. FR-5"""
        pass

    def can_clarify_again(self, state: PipelineState) -> bool:
        """False once MAX_CLARIFICATIONS questions have been asked. FR-7"""
        pass

    def build_question(self, state: PipelineState) -> str:
        """One question about the attribute the agent is least sure of. FR-5"""
        pass

    def _parse_reply(self, text: str) -> dict:
        """Parse the LLM's JSON reply; raise ValueError if malformed."""
        pass
