"""Imported collectibles adapter. FR-51"""
from model.domains.adapter import DomainAdapter


class ImportedCollectiblesAdapter(DomainAdapter):
    name = "imported_collectibles"
    display_name = "Imported collectibles"
    attribute_keys = ["country_of_origin", "maker", "series", "packaging_condition", "label_language"]

    # Packaging words -> condition (boxed imports lose a lot of value with a bad box).
    PACKAGING_SCORES = [("sealed", 1.0), ("mint", 1.0), ("excellent", 0.95), ("good", 0.85),
                        ("fair", 0.65), ("no box", 0.5), ("missing", 0.5), ("damaged", 0.4), ("poor", 0.4)]

    # Country -> the language its labels are normally printed in.
    COUNTRY_LANGUAGE = {"japan": "japanese", "korea": "korean", "south korea": "korean", "china": "chinese",
                        "taiwan": "chinese", "france": "french", "germany": "german", "italy": "italian",
                        "spain": "spanish", "mexico": "spanish", "russia": "russian"}

    def identify_prompt(self, user_answer: str | None = None) -> str:
        return self._prompt(
            "Identify the country it was made in, the maker, and the series or line it belongs to. "
            "Describe the packaging (packaging_condition, e.g. sealed, good, damaged, no box) and the "
            "language printed on the label (label_language).",
            user_answer)

    def build_query(self, attributes: dict) -> dict:
        """series + maker + country_of_origin."""
        return self._query(attributes, ["series", "maker", "country_of_origin"])

    def broaden_query(self, query: dict) -> dict | None:
        """Drop the maker, then the country."""
        return self._broaden(query, ["maker", "country_of_origin"])

    def score_condition(self, attributes: dict) -> float:
        """Packaging condition weighs heavily for boxed imports."""
        packaging = str(attributes.get("packaging_condition") or "").lower()
        start = next((score for word, score in self.PACKAGING_SCORES if word in packaging), 1.0)
        return self._flaw_score(attributes, start)

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag a label language that does not match the claimed origin."""
        country = str(attributes.get("country_of_origin") or "").strip().lower()
        language = str(attributes.get("label_language") or "").strip().lower()
        expected = self.COUNTRY_LANGUAGE.get(country)
        if not expected or not language or expected in language:
            return []
        return [f"The label is in {language.title()}, but items made in {country.title()} "
                f"usually have {expected.title()} labels. It may be a reproduction or re-export."]
