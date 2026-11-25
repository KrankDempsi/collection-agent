"""ConfirmDialog: accept or correct the identification. UC-4"""
import tkinter as tk


class ConfirmDialog(tk.Toplevel):
    def __init__(self, parent, controller, item):
        super().__init__(parent)
        self.controller = controller
        self.item = item

    def build_layout(self) -> None:
        """Editable name + one entry per attribute, confidence, authenticity flags,
        Confirm and Cancel."""
        pass

    def on_confirm(self) -> None:
        """Collect changed fields, controller.confirm_identification(corrections). FR-10, FR-11"""
        pass

    def on_cancel(self) -> None:
        """controller.cancel()."""
        pass
