"""NoDataDialog: no comps found; enter a value or cancel. UC-6"""
import tkinter as tk
from tkinter import ttk


def parse_value(text: str) -> float | None:
    """A positive dollar amount from what the user typed ("$120", "120.50"), or None."""
    try:
        value = float(text.strip().lstrip("$").replace(",", ""))
    except ValueError:
        return None
    return value if value > 0 else None


class NoDataDialog(tk.Toplevel):
    def __init__(self, parent, controller, reason: str, item=None):
        super().__init__(parent)
        self.controller = controller
        self.reason = reason
        self.item = item
        self.title("No price data")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.build_layout()
        self.grab_set()

    def build_layout(self) -> None:
        """Explain what is missing (FR-19), value entry, Enter Value and Cancel."""
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)
        ttk.Label(body, text="Couldn't find a price", font=("TkDefaultFont", 13, "bold")).pack(anchor=tk.W)
        ttk.Label(body, text=self.reason, wraplength=360).pack(anchor=tk.W, pady=(4, 0))
        ttk.Label(body, text="The app won't guess. If you know what it's worth, enter it below.",
                  foreground="gray", wraplength=360).pack(anchor=tk.W, pady=(8, 4))   # FR-18
        row = ttk.Frame(body)
        row.pack(anchor=tk.W)
        ttk.Label(row, text="Value $").pack(side=tk.LEFT)
        self.value_var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.value_var, width=12)
        entry.pack(side=tk.LEFT)
        entry.focus_set()
        self.error_var = tk.StringVar()
        ttk.Label(body, textvariable=self.error_var, foreground="#b00020").pack(anchor=tk.W)
        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(buttons, text="Cancel scan", command=self.on_cancel).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Use this value", command=self.on_enter_value).pack(side=tk.RIGHT, padx=(0, 6))
        self.bind("<Return>", lambda e: self.on_enter_value())

    def on_enter_value(self) -> None:
        """Validate a positive number, controller.submit_manual_value(value). FR-20"""
        value = parse_value(self.value_var.get())
        if value is None:
            self.error_var.set("Enter a dollar amount above zero, like 120 or 89.99.")
            return
        self.destroy()
        self.controller.submit_manual_value(value)

    def on_cancel(self) -> None:
        """controller.cancel()."""
        self.destroy()
        self.controller.cancel()
