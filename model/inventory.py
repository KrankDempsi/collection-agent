"""Inventory: the saved portfolio that agents and views read from."""
from model.item import Item


class Inventory:
    """Holds saved items and persists them to a JSON file."""

    def __init__(self, path: str = "data/inventory.json", photo_dir: str = "data/photos"):
        self.path = path
        self.photo_dir = photo_dir
        self._items: dict[str, Item] = {}

    def add(self, item: Item) -> None:
        """Add or replace an item by item_id. FR-21"""
        pass

    def get(self, item_id: str) -> Item:
        """Return one item; raise KeyError if missing."""
        pass

    def all(self) -> list[Item]:
        """Return every item. FR-22"""
        pass

    def owned(self) -> list[Item]:
        """Return items with status OWNED (the ones revaluation covers). FR-27"""
        pass

    def find_by_domain(self, domain: str) -> list[Item]:
        """Return items in one domain."""
        pass

    def update(self, item_id: str, **fields) -> Item:
        """Change name, attributes or status of an item. FR-24"""
        pass

    def remove(self, item_id: str) -> None:
        """Delete an item, its history and its stored photo. FR-25, NFR-14"""
        pass

    def delete_all(self) -> None:
        """Delete every item and stored photo. FR-26"""
        pass

    def total_value(self) -> float:
        """Sum of estimated_value over items that have one. FR-22"""
        pass

    def save(self) -> None:
        """Write all items to self.path. FR-23"""
        pass

    def load(self) -> None:
        """Load items from self.path; start empty if the file is missing. FR-23"""
        pass
