"""DomainAdapter: what each collecting domain plugs into the framework. FR-47"""
import re
from abc import ABC, abstractmethod


class DomainAdapter(ABC):
    """One collecting domain. Adding a domain = one subclass + cache file + registry entry. FR-44"""

    name: str = "domain"            # registry key and cache file name
    display_name: str = "Domain"    # shown in the Scan window (FR-45)
    attribute_keys: list[str] = []  # attributes the Perception Agent must fill in

    FLAW_PENALTY = 0.15             # each listed flaw takes this much off condition
    MIN_CONDITION = 0.1

    @abstractmethod
    def identify_prompt(self, user_answer: str | None = None) -> str:
        """Prompt telling the LLM what to extract from the photo, as JSON with
        name, attribute_keys, confidence, flaws and authenticity notes."""
        pass

    @abstractmethod
    def build_query(self, attributes: dict) -> dict:
        """Market search query built from the item's attributes. Main identifier first."""
        pass

    @abstractmethod
    def broaden_query(self, query: dict) -> dict | None:
        """Drop the most specific field; None if nothing left to drop. FR-17"""
        pass

    @abstractmethod
    def score_condition(self, attributes: dict) -> float:
        """Condition from 0.0 (poor) to 1.0 (mint). FR-3"""
        pass

    @abstractmethod
    def check_authenticity(self, attributes: dict) -> list[str]:
        """Plain-language authenticity concerns; empty list if none. FR-52"""
        pass

    # ---------- Shared helpers for subclasses ----------

    def _prompt(self, look_for: str, user_answer: str | None) -> str:
        """Standard identify prompt. Always names the domain, and always passes the owner's
        answer as 'The owner adds: ...' (DemoLLMClient relies on that phrase)."""
        keys = ", ".join(f'"{k}"' for k in self.attribute_keys)
        prompt = (f"You are identifying a {self.display_name.lower()} item from a photo for a collector.\n"
                  f"{look_for}\n"
                  "Reply with JSON only, no other text:\n"
                  '{"name": short item name, "confidence": 0 to 1, '
                  f'"attributes": {{{keys}}}, "authenticity_notes": [anything that looks off]}}\n'
                  "Use null for anything you can't see. Put visible damage in \"flaws\" as a list if that key is asked for.")
        if user_answer:
            prompt += f"\nThe owner adds: {user_answer}"
        return prompt

    @staticmethod
    def _query(attributes: dict, order: list[str]) -> dict:
        """Query with the fields in `order` that have a real value ("unknown" doesn't count)."""
        return {k: attributes[k] for k in order
                if attributes.get(k) and str(attributes[k]).strip().lower() not in ("unknown", "none", "null")}

    @staticmethod
    def _broaden(query: dict, drop_order: list[str]) -> dict | None:
        """Copy of the query without the first field in drop_order it still has; None if none left."""
        for field in drop_order:
            if field in query and len(query) > 1:
                return {k: v for k, v in query.items() if k != field}
        return None

    def _flaw_score(self, attributes: dict, start: float = 1.0) -> float:
        """Start from `start` and take FLAW_PENALTY off per listed flaw."""
        flaws = attributes.get("flaws") or []
        if isinstance(flaws, str):
            flaws = [f for f in re.split(r"[;,]", flaws) if f.strip()]
        return round(max(self.MIN_CONDITION, start - self.FLAW_PENALTY * len(flaws)), 2)

    @staticmethod
    def _is_no(value) -> bool:
        """True for answers like no / none / missing / false."""
        return str(value).strip().lower() in ("no", "none", "missing", "false", "0", "")

    @staticmethod
    def _year(text) -> int | None:
        """First 4-digit year in a value like '1980s' or 'circa 1996'."""
        match = re.search(r"(19|20)\d{2}", str(text or ""))
        return int(match.group()) if match else None
