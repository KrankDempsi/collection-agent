"""Sports memorabilia adapter. FR-49"""
import re

from model.domains.adapter import DomainAdapter


class SportsMemorabiliaAdapter(DomainAdapter):
    name = "sports_memorabilia"
    display_name = "Sports memorabilia"
    attribute_keys = ["player", "team", "year", "item_type", "autograph", "grade"]

    # Autograph authenticators. A plain "PSA 8" is a card grade, not proof the signature is real.
    CERTIFIERS = ("psa/dna", "jsa", "beckett", "bas", "coa", "certified", "authenticated")

    def identify_prompt(self, user_answer: str | None = None) -> str:
        return self._prompt(
            "Identify the player, team, year and item type (card, jersey, ball). Note whether it's signed "
            "(autograph) and any grading slab or certification sticker (grade), like PSA 8 or JSA.",
            user_answer)

    def build_query(self, attributes: dict) -> dict:
        """player + item_type + year (+ grade, + autograph)."""
        query = self._query(attributes, ["player", "item_type", "year", "grade"])
        if attributes.get("autograph") and not self._is_no(attributes["autograph"]):
            query["autograph"] = "signed"          # signed items sell for more, so search for signed ones
        return query

    def broaden_query(self, query: dict) -> dict | None:
        """Drop grade, then year, then autograph."""
        return self._broaden(query, ["grade", "year", "autograph"])

    def score_condition(self, attributes: dict) -> float:
        """Use grade if present (PSA 8 -> 0.8), otherwise deduct for visible wear."""
        grade = re.search(r"\b(10|[1-9](\.5)?)\b", str(attributes.get("grade") or ""))
        if grade:
            return round(float(grade.group(1)) / 10, 2)
        return self._flaw_score(attributes)

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag an autograph with no certification."""
        autograph = attributes.get("autograph")
        if not autograph or self._is_no(autograph):
            return []
        proof = f"{autograph} {attributes.get('grade') or ''}".lower()
        if any(c in proof for c in self.CERTIFIERS):
            return []
        return ["The autograph isn't certified (no PSA/DNA, JSA or Beckett), so treat it as unverified."]
