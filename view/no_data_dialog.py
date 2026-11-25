"""NoDataDialog: no comps found; enter a value or cancel. UC-6"""
import tkinter as tk


class NoDataDialog(tk.Toplevel):
    def __init__(self, parent, controller, reason: str):
        super().__init__(parent)
        self.controller = controller
        self.reason = reason

    def build_layout(self) -> None:
        """Explain what is missing (FR-19), value entry, Enter Value and Cancel."""
        pass

    def on_enter_value(self) -> None:
        """Validate a positive number, controller.submit_manual_value(value). FR-20"""
        pass

    def on_cancel(self) -> None:
        """controller.cancel()."""
        pass
