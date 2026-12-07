"""Vintage clothing adapter. FR-48"""
from model.domains.adapter import DomainAdapter


class VintageClothingAdapter(DomainAdapter):
    name = "vintage_clothing"
    display_name = "Vintage clothing"
    attribute_keys = ["brand", "era", "item_type", "material", "tag_style", "flaws"]

    # Tag styles and the years they were used: (first year, last year). None = open-ended.
    TAG_YEARS = {
        "big e": (None, 1971),         # Levi's red tab with a capital E
        "small e": (1971, None),
        "made in china": (1990, None),
        "qr code": (2015, None),
        "union label": (None, 1995),
    }

    def identify_prompt(self, user_answer: str | None = None) -> str:
        return self._prompt(
            "Look at the label and tags first: brand, how the tag is printed (tag_style), "
            "the era it's from (like 1980s), the garment type, fabric, and any holes, stains or fading.",
            user_answer)

    def build_query(self, attributes: dict) -> dict:
        """brand + item_type + era."""
        return self._query(attributes, ["brand", "item_type", "era"])

    def broaden_query(self, query: dict) -> dict | None:
        """Drop era first, then the garment type."""
        return self._broaden(query, ["era", "item_type"])

    def score_condition(self, attributes: dict) -> float:
        """Deduct per listed flaw (holes, stains, fading)."""
        return self._flaw_score(attributes)

    def check_authenticity(self, attributes: dict) -> list[str]:
        """Flag a tag_style that does not match the claimed era."""
        tag = str(attributes.get("tag_style") or "").lower()
        era = self._year(attributes.get("era"))
        if not tag or era is None:
            return []
        flags = []
        for style, (first, last) in self.TAG_YEARS.items():
            if style not in tag:
                continue
            if first is not None and era + 9 < first:
                flags.append(f"The \"{style}\" tag wasn't used until {first}, but the item looks like it's from the {era}s.")
            if last is not None and era > last:
                flags.append(f"The \"{style}\" tag stopped being used around {last}, but the item looks like it's from the {era}s.")
        return flags
