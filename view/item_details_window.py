"""ItemDetailsWindow: one item's details and value-history chart. UC-11"""
import tkinter as tk


class ItemDetailsWindow(tk.Toplevel):
    def __init__(self, parent, item):
        super().__init__(parent)
        self.item = item

    def build_layout(self) -> None:
        """Photo thumbnail, attributes, condition, authenticity flags, latest recommendation. FR-34"""
        pass

    def draw_history_chart(self, canvas: tk.Canvas) -> None:
        """Line chart of value vs date on a Canvas; stale, cached and user points marked. FR-35, FR-36"""
        pass
