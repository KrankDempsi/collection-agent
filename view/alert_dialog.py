"""AlertDialog: items whose value moved past the threshold. UC-9"""
import tkinter as tk


class AlertDialog(tk.Toplevel):
    def __init__(self, parent, alerts):
        super().__init__(parent)
        self.alerts = alerts

    def build_layout(self) -> None:
        """Table: item, old value, new value, % change, SELL/HOLD suggestion and reason; OK. FR-28, FR-29"""
        pass
