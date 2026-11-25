"""DomainAdapter: what each collecting domain plugs into the framework. FR-47"""
from abc import ABC, abstractmethod


class DomainAdapter(ABC):
    """One collecting domain. Adding a domain = one subclass + cache file + registry entry. FR-44"""

    name: str = "domain"            # registry key and cache file name
    display_name: str = "Domain"    # shown in the Scan window (FR-45)
    attribute_keys: list[str] = []  # attributes the Perception Agent must fill in

    @abstractmethod
    def identify_prompt(self, user_answer: str | None = None) -> str:
        """Prompt telling the LLM what to extract from the photo, as JSON with
        name, attribute_keys, confidence, flaws and authenticity notes."""
        pass

    @abstractmethod
    def build_query(self, attributes: dict) -> dict:
        """Market search query built from the item's attributes."""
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
