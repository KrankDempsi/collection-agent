"""Imported collectibles adapter. FR-51"""
from model.domains.adapter import DomainAdapter


class ImportedCollectiblesAdapter(DomainAdapter):
    name = "imported_collectibles"
    display_name = "Imported collectibles"
    attribute_keys = ["country_of_origin", "maker", "series", "packaging_condition", "label_language"]

    def identify_prompt(self, user_answer: str | None = None) -> str:
        pass

    def build_query(self, attributes: dict) -> dict:
        """maker + series (+ country_of_origin)."""
        pass

    def broaden_query(self, query: dict) -> dict | None:
        """Drop series detail, then country."""
        pass

    def score_condition(self, attributes: dict) -> float:
        """Packaging condition weighs heavily for boxed imports."""
        pass

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag a label language that does not match the claimed origin."""
        pass
