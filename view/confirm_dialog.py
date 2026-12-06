"""ConfirmDialog: accept or correct the identification. UC-4"""
import tkinter as tk
from tkinter import ttk


def corrections_from(item, name: str, attributes: dict) -> dict:
    """Only the fields the user actually changed (FR-11 marks these as user-provided)."""
    changes = {}
    if name.strip() and name.strip() != item.name:
        changes["name"] = name.strip()
    for key, value in attributes.items():
        if value.strip() != str(item.attributes.get(key, "")):
            changes[key] = value.strip()
    return changes


class ConfirmDialog(tk.Toplevel):
    def __init__(self, parent, controller, item):
        super().__init__(parent)
        self.controller = controller
        self.item = item
        self.title("Is this right?")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.build_layout()
        self.grab_set()

    def build_layout(self) -> None:
        """Editable name + one entry per attribute, confidence, authenticity flags,
        Confirm and Cancel."""
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)
        ttk.Label(body, text=f"The AI is {self.item.confidence:.0%} sure. Fix anything that's wrong:",
                  foreground="gray").pack(anchor=tk.W, pady=(0, 8))

        form = ttk.Frame(body)
        form.pack(fill=tk.X)
        ttk.Label(form, text="Name").grid(row=0, column=0, sticky=tk.W, pady=3, padx=(0, 10))
        self.name_var = tk.StringVar(value=self.item.name)
        ttk.Entry(form, textvariable=self.name_var, width=36).grid(row=0, column=1, sticky=tk.EW, pady=3)
        self.attr_vars: dict[str, tk.StringVar] = {}
        for row, (key, value) in enumerate(self.item.attributes.items(), start=1):
            ttk.Label(form, text=key.replace("_", " ").capitalize()).grid(row=row, column=0, sticky=tk.W, pady=3, padx=(0, 10))
            var = tk.StringVar(value=str(value))
            ttk.Entry(form, textvariable=var, width=36).grid(row=row, column=1, sticky=tk.EW, pady=3)
            self.attr_vars[key] = var

        for flag in self.item.authenticity_flags:     # FR-52: warn, never certify
            ttk.Label(body, text=f"⚠ {flag}", foreground="#a15c00", wraplength=360).pack(anchor=tk.W, pady=(8, 0))

        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X, pady=(14, 0))
        ttk.Button(buttons, text="Cancel", command=self.on_cancel).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Looks right, find its value", command=self.on_confirm).pack(side=tk.RIGHT, padx=(0, 6))

    def on_confirm(self) -> None:
        """Collect changed fields, controller.confirm_identification(corrections). FR-10, FR-11"""
        corrections = corrections_from(self.item, self.name_var.get(),
                                       {k: v.get() for k, v in self.attr_vars.items()})
        self.destroy()
        self.controller.confirm_identification(corrections or None)

    def on_cancel(self) -> None:
        """controller.cancel()."""
        self.destroy()
        self.controller.cancel()
