"""ResultDialog: value, recommendation, reasons and step log. UC-5"""
import tkinter as tk


class ResultDialog(tk.Toplevel):
    def __init__(self, parent, controller, state):
        super().__init__(parent)
        self.controller = controller
        self.state = state

    def build_layout(self) -> None:
        """Item name, value (with live/cached/user label), comps count and sources,
        recommendation, reasons, collapsible step log, Save and Discard.
        FR-13, FR-16, FR-42, FR-53"""
        pass

    def on_save(self) -> None:
        """controller.save_current_item(). FR-21"""
        pass

    def on_discard(self) -> None:
        """controller.reset()."""
        pass
