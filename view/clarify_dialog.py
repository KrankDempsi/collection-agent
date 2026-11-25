"""ClarifyDialog: the agent's question when confidence is low. UC-2"""
import tkinter as tk


class ClarifyDialog(tk.Toplevel):
    def __init__(self, parent, controller, question: str):
        super().__init__(parent)
        self.controller = controller
        self.question = question

    def build_layout(self) -> None:
        """Question label, answer entry, Submit and Cancel."""
        pass

    def on_submit(self) -> None:
        """controller.submit_clarification(answer). FR-6"""
        pass

    def on_cancel(self) -> None:
        """controller.cancel()."""
        pass
