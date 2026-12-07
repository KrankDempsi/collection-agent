"""PerceptionAgent: identifies an item from a photo."""
import json
import os
import uuid

from model.agents.base_agent import Agent
from model.agents.llm_client import LLMClient
from model.domains.adapter import DomainAdapter
from model.domains.registry import DomainRegistry
from model.item import Item
from model.pipeline_state import PipelineState


class PerceptionAgent(Agent):
    """Uses the LLM with vision and the domain's prompt to identify the item."""

    name = "perception"
    CONFIDENCE_THRESHOLD = 0.70   # FR-5
    MAX_CLARIFICATIONS = 2        # FR-7
    ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png")  # FR-8
    MAX_PHOTO_BYTES = 7_000_000   # Claude takes up to 10 MB once base64-encoded (about 7.5 MB raw)

    def __init__(self, llm: LLMClient, registry: DomainRegistry):
        self.llm = llm
        self.registry = registry

    @staticmethod
    def validate_photo(photo_path: str) -> str | None:
        """Plain-language error if the photo is missing, wrong type or unreadable; else None. FR-8, FR-9"""
        if not photo_path or not os.path.isfile(photo_path):
            return "That photo couldn't be found. Please pick another file."
        if not photo_path.lower().endswith(PerceptionAgent.ALLOWED_EXTENSIONS):
            return "Please pick a JPG or PNG photo."
        if os.path.getsize(photo_path) > PerceptionAgent.MAX_PHOTO_BYTES:
            return "That photo is too big (over 7 MB). Try a smaller one, or a screenshot of it."
        try:
            with open(photo_path, "rb") as f:
                if not f.read(1):
                    return "That photo file is empty. Please pick another file."
        except OSError:
            return "That photo couldn't be opened. Please pick another file."
        return None

    def run(self, state: PipelineState) -> PipelineState:
        """Create or update state.item: name, attributes, confidence, condition,
        authenticity flags. Includes state.user_answer when re-running. FR-2, FR-3, FR-6, FR-52"""
        adapter = self.registry.get(state.domain)
        prompt = adapter.identify_prompt(state.user_answer) or self._fallback_prompt(adapter, state.user_answer)
        data = self._parse_reply(self.llm.complete(prompt, state.photo_path))

        item = state.item or Item(item_id=uuid.uuid4().hex[:8], domain=state.domain)
        item.name = data["name"]
        item.attributes = data["attributes"]
        item.confidence = data["confidence"]
        score = adapter.score_condition(item.attributes)
        # FR-3: the adapter's rules decide condition. The AI's own estimate is only a backup
        # for an adapter that can't score (returns None).
        item.condition_score = score if score is not None else data.get("condition", 1.0)
        item.authenticity_flags = (adapter.check_authenticity(item.attributes) or []) + data.get("authenticity_notes", [])
        item.photo_path = state.photo_path
        item.goal = state.goal
        item.asking_price = state.asking_price
        state.item = item
        state.log("perceiving", self.name, f"identified {item.name} ({item.confidence:.0%} confident)")
        return state

    def needs_clarification(self, state: PipelineState) -> bool:
        """True when confidence is below CONFIDENCE_THRESHOLD. FR-5"""
        return state.item.confidence < self.CONFIDENCE_THRESHOLD

    def can_clarify_again(self, state: PipelineState) -> bool:
        """False once MAX_CLARIFICATIONS questions have been asked. FR-7"""
        return state.clarification_count < self.MAX_CLARIFICATIONS

    def build_question(self, state: PipelineState) -> str:
        """One question about the attribute the agent is least sure of. FR-5"""
        adapter = self.registry.get(state.domain)
        missing = [k for k in adapter.attribute_keys if not state.item.attributes.get(k)]
        if missing:
            return f"I'm not sure about the {missing[0].replace('_', ' ')}. Can you tell me?"
        return "Is there a tag or label with more detail you can describe?"

    def _parse_reply(self, text: str) -> dict:
        """Parse the LLM's JSON reply; raise ValueError if malformed."""
        text = text.strip()
        if text.startswith("```"):                       # models sometimes wrap JSON in a code fence
            text = text.strip("`").removeprefix("json").strip()
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            raise ValueError("AI reply was not valid JSON")
        if not isinstance(data, dict) or not data.get("name"):
            raise ValueError("AI reply has no item name")
        try:
            data["confidence"] = float(data["confidence"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("AI reply has no usable confidence")
        if not 0.0 <= data["confidence"] <= 1.0:
            raise ValueError("AI confidence must be between 0 and 1")
        if not isinstance(data.get("attributes", {}), dict):
            raise ValueError("AI attributes must be an object")
        data.setdefault("attributes", {})
        return data

    @staticmethod
    def _fallback_prompt(adapter: DomainAdapter, user_answer: str | None) -> str:
        """Backup prompt for an adapter that returns no prompt of its own."""
        prompt = (f"Identify the {adapter.display_name.lower()} item in this photo. Reply with JSON only: "
                  f'{{"name": str, "confidence": 0-1, "attributes": {{{", ".join(adapter.attribute_keys)}}}}}')
        if user_answer:
            prompt += f"\nThe owner adds: {user_answer}"
        return prompt
