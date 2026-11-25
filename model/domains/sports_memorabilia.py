"""Sports memorabilia adapter. FR-49"""
from model.domains.adapter import DomainAdapter


class SportsMemorabiliaAdapter(DomainAdapter):
    name = "sports_memorabilia"
    display_name = "Sports memorabilia"
    attribute_keys = ["player", "team", "year", "item_type", "autograph", "grade"]

    def identify_prompt(self, user_answer: str | None = None) -> str:
        pass

    def build_query(self, attributes: dict) -> dict:
        """player + item_type + year (+ autograph, + grade)."""
        pass

    def broaden_query(self, query: dict) -> dict | None:
        """Drop grade, then year."""
        pass

    def score_condition(self, attributes: dict) -> float:
        """Use grade if present, otherwise deduct for visible wear."""
        pass

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag an autograph with no certification."""
        pass
