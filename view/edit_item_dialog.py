"""EditItemDialog: change a saved item's name, attributes or status. UC-8"""
import tkinter as tk
from tkinter import ttk

from model.item import ItemStatus


class EditItemDialog(tk.Toplevel):
    EDITABLE_STATUSES = [ItemStatus.OWNED, ItemStatus.WANTED, ItemStatus.SOLD]

    def __init__(self, parent, controller, item, on_saved=None):
        super().__init__(parent)
        self.controller = controller
        self.item = item
        self.on_saved = on_saved
        self.title("Edit item")
        self.resizable(False, False)
        self.transient(parent)
        self.build_layout()
        self.grab_set()

    def build_layout(self) -> None:
        """Name, attribute entries, status dropdown (owned/wanted/sold), Save and Cancel."""
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)

        ttk.Label(body, text="Name").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.name_var = tk.StringVar(value=self.item.name)
        ttk.Entry(body, textvariable=self.name_var, width=34).grid(row=0, column=1, sticky=tk.EW, pady=3)

        self.attr_vars: dict[str, tk.StringVar] = {}
        for row, (key, value) in enumerate(self.item.attributes.items(), start=1):
            ttk.Label(body, text=key.replace("_", " ").capitalize()).grid(row=row, column=0, sticky=tk.W, pady=3, padx=(0, 10))
            var = tk.StringVar(value=str(value))
            ttk.Entry(body, textvariable=var, width=34).grid(row=row, column=1, sticky=tk.EW, pady=3)
            self.attr_vars[key] = var

        row = len(self.attr_vars) + 1
        ttk.Label(body, text="Status").grid(row=row, column=0, sticky=tk.W, pady=3)
        self.status_var = tk.StringVar(value=self.item.status.value)
        ttk.Combobox(body, textvariable=self.status_var, state="readonly",
                     values=[s.value for s in self.EDITABLE_STATUSES]).grid(row=row, column=1, sticky=tk.W, pady=3)

        self.error_var = tk.StringVar()
        ttk.Label(body, textvariable=self.error_var, foreground="#b00020").grid(row=row + 1, column=0, columnspan=2, sticky=tk.W)

        buttons = ttk.Frame(body)
        buttons.grid(row=row + 2, column=0, columnspan=2, sticky=tk.E, pady=(10, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Save", command=self.on_save).pack(side=tk.RIGHT, padx=(0, 6))
        self.bind("<Escape>", lambda e: self.destroy())

    def on_save(self) -> None:
        """Save through the controller (NFR-10). FR-24"""
        name = self.name_var.get().strip()
        if not name:
            self.error_var.set("The item needs a name.")
            return
        attributes = {k: v.get().strip() for k, v in self.attr_vars.items()}
        self.controller.update_item(self.item.item_id, name=name, attributes=attributes,
                                    status=ItemStatus(self.status_var.get()))
        self.destroy()
        if self.on_saved:
            self.on_saved()
