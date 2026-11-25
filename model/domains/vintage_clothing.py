"""Vintage clothing adapter. FR-48"""
from model.domains.adapter import DomainAdapter


class VintageClothingAdapter(DomainAdapter):
    name = "vintage_clothing"
    display_name = "Vintage clothing"
    attribute_keys = ["brand", "era", "item_type", "material", "tag_style", "flaws"]

    def identify_prompt(self, user_answer: str | None = None) -> str:
        pass

    def build_query(self, attributes: dict) -> dict:
        """brand + item_type + era."""
        pass

    def broaden_query(self, query: dict) -> dict | None:
        """Drop era first."""
        pass

    def score_condition(self, attributes: dict) -> float:
        """Deduct per listed flaw (holes, stains, fading)."""
        pass

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag a tag_style that does not match the claimed era."""
        pass
