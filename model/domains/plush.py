"""Plush adapter. FR-50"""
from model.domains.adapter import DomainAdapter


class PlushAdapter(DomainAdapter):
    name = "plush"
    display_name = "Plushes"
    attribute_keys = ["maker", "character", "year", "size", "hang_tag", "tush_tag", "flaws"]

    MISSING_TAG_PENALTY = 0.2

    def identify_prompt(self, user_answer: str | None = None) -> str:
        return self._prompt(
            "Identify the maker and character. Check for the paper hang tag (hang_tag) and the sewn-in "
            "tush tag (tush_tag): answer yes or no for each. Note size, year if printed, and any wear.",
            user_answer)

    def build_query(self, attributes: dict) -> dict:
        """maker + character + size + year."""
        return self._query(attributes, ["maker", "character", "size", "year"])

    def broaden_query(self, query: dict) -> dict | None:
        """Drop year, then size."""
        return self._broaden(query, ["year", "size"])

    def score_condition(self, attributes: dict) -> float:
        """Missing tags and listed flaws lower the score."""
        start = 1.0
        for tag in ("hang_tag", "tush_tag"):
            if tag in attributes and self._is_no(attributes[tag]):
                start -= self.MISSING_TAG_PENALTY
        return self._flaw_score(attributes, start)

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag a missing tush tag (the sewn-in tag is the main proof of who made it)."""
        if "tush_tag" in attributes and self._is_no(attributes["tush_tag"]):
            return ["No tush tag, so the maker can't be confirmed. Fakes often skip the sewn-in tag."]
        return []
