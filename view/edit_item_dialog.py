"""EditItemDialog: change a saved item's name, attributes or status. UC-8"""
import tkinter as tk


class EditItemDialog(tk.Toplevel):
    def __init__(self, parent, inventory, item):
        super().__init__(parent)
        self.inventory = inventory
        self.item = item

    def build_layout(self) -> None:
        """Name, attribute entries, status dropdown (owned/wanted/sold), Save and Cancel."""
        pass

    def on_save(self) -> None:
        """inventory.update(...), inventory.save(). FR-24"""
        pass
