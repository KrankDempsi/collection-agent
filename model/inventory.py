"""Inventory: the saved portfolio that agents and views read from."""
import json
import os
import shutil

from model.item import Item, ItemStatus


class Inventory:
    """Holds saved items and persists them to a JSON file."""

    EDITABLE_FIELDS = {"name", "attributes", "status"}   # FR-24

    def __init__(self, path: str = "data/inventory.json", photo_dir: str = "data/photos"):
        self.path = path
        self.photo_dir = photo_dir
        self._items: dict[str, Item] = {}

    def add(self, item: Item) -> None:
        """Add or replace an item by item_id. FR-21"""
        self._items[item.item_id] = item

    def get(self, item_id: str) -> Item:
        """Return one item; raise KeyError if missing."""
        return self._items[item_id]

    def all(self) -> list[Item]:
        """Return every item. FR-22"""
        return list(self._items.values())

    def owned(self) -> list[Item]:
        """Return items with status OWNED (the ones revaluation covers). FR-27"""
        return [i for i in self._items.values() if i.status == ItemStatus.OWNED]

    def find_by_domain(self, domain: str) -> list[Item]:
        """Return items in one domain."""
        return [i for i in self._items.values() if i.domain == domain]

    def update(self, item_id: str, **fields) -> Item:
        """Change name, attributes or status of an item. FR-24"""
        bad = set(fields) - self.EDITABLE_FIELDS
        if bad:
            raise ValueError(f"Can't edit: {', '.join(sorted(bad))}")
        item = self.get(item_id)
        if "status" in fields and not isinstance(fields["status"], ItemStatus):
            fields["status"] = ItemStatus(fields["status"])
        for key, value in fields.items():
            setattr(item, key, value)
        return item

    def remove(self, item_id: str) -> None:
        """Delete an item, its history and its stored photo. FR-25, NFR-14"""
        item = self._items.pop(item_id)
        self._delete_photo(item)

    def delete_all(self) -> None:
        """Delete every item and stored photo. FR-26"""
        for item in self._items.values():
            self._delete_photo(item)
        self._items.clear()

    def total_value(self) -> float:
        """Sum of estimated_value over items that have one. FR-22"""
        return sum(i.estimated_value for i in self._items.values() if i.estimated_value is not None)

    def save(self) -> None:
        """Write all items to self.path. FR-23"""
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w") as f:
            json.dump([i.to_dict() for i in self._items.values()], f, indent=2)

    def load(self) -> None:
        """Load items from self.path; start empty if the file is missing. FR-23"""
        self._items.clear()
        if not os.path.exists(self.path):
            return
        with open(self.path) as f:
            for data in json.load(f):
                item = Item.from_dict(data)
                self._items[item.item_id] = item

    def _delete_photo(self, item: Item) -> None:
        """Delete the item's photo, but only our stored copy inside photo_dir."""
        if not item.photo_path or not os.path.exists(item.photo_path):
            return
        photo_dir = os.path.abspath(self.photo_dir)
        if os.path.commonpath([photo_dir, os.path.abspath(item.photo_path)]) == photo_dir:
            os.remove(item.photo_path)