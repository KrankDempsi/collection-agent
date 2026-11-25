"""Plush adapter. FR-50"""
from model.domains.adapter import DomainAdapter


class PlushAdapter(DomainAdapter):
    name = "plush"
    display_name = "Plushes"
    attribute_keys = ["maker", "character", "year", "size", "hang_tag", "tush_tag", "flaws"]

    def identify_prompt(self, user_answer: str | None = None) -> str:
        pass

    def build_query(self, attributes: dict) -> dict:
        """maker + character + size (+ tags attached)."""
        pass

    def broaden_query(self, query: dict) -> dict | None:
        """Drop size, then year."""
        pass

    def score_condition(self, attributes: dict) -> float:
        """Missing tags and listed flaws lower the score."""
        pass

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag a missing tush tag or a maker/character mismatch."""
        pass
