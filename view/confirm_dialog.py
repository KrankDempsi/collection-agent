"""ConfirmDialog: accept or correct the identification. UC-4

Basic version (step 4): shows what the AI found with Confirm / Cancel.
Editing the name and details (FR-10, FR-11) arrives in step 7.
"""
import tkinter as tk
from tkinter import ttk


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
        """Name, confidence, attributes and authenticity flags, with Confirm and Cancel."""
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)
        ttk.Label(body, text=self.item.name, font=("TkDefaultFont", 14, "bold")).pack(anchor=tk.W)
        ttk.Label(body, text=f"{self.item.confidence:.0%} sure", foreground="gray").pack(anchor=tk.W, pady=(0, 8))

        details = ttk.Frame(body)
        details.pack(fill=tk.X)
        for row, (key, value) in enumerate(self.item.attributes.items()):
            ttk.Label(details, text=key.replace("_", " ").capitalize() + ":").grid(row=row, column=0, sticky=tk.W, padx=(0, 10))
            ttk.Label(details, text=str(value)).grid(row=row, column=1, sticky=tk.W)

        for flag in self.item.authenticity_flags:     # FR-52: warn, never certify
            ttk.Label(body, text=f"⚠ {flag}", foreground="#a15c00", wraplength=340).pack(anchor=tk.W, pady=(8, 0))

        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X, pady=(14, 0))
        ttk.Button(buttons, text="Cancel", command=self.on_cancel).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Yes, find its value", command=self.on_confirm).pack(side=tk.RIGHT, padx=(0, 6))

    def on_confirm(self) -> None:
        """controller.confirm_identification(). Corrections come in step 7. FR-10"""
        self.destroy()
        self.controller.confirm_identification()

    def on_cancel(self) -> None:
        """controller.cancel()."""
        self.destroy()
        self.controller.cancel()
