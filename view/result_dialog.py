"""ResultDialog: value, recommendation, reasons and step log. UC-5"""
import tkinter as tk
from tkinter import ttk

from model.item import Recommendation, ValueSource

# How each recommendation is shown: plain words + one colour (NFR-12).
RECOMMENDATION_STYLE: dict[Recommendation, tuple[str, str]] = {
    Recommendation.BUY: ("BUY", "#1b7f3b"),
    Recommendation.PASS: ("PASS", "#b00020"),
    Recommendation.HOLD: ("HOLD", "#1f5fa8"),
    Recommendation.SELL: ("SELL", "#b35c00"),
    Recommendation.INSUFFICIENT_DATA: ("NOT ENOUGH DATA", "#555555"),
}


class ResultDialog(tk.Toplevel):
    def __init__(self, parent, controller, state):
        super().__init__(parent)
        self.controller = controller
        self.state = state
        self.title("Scan result")
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.on_discard)
        self.build_layout()
        self.grab_set()

    def build_layout(self) -> None:
        """Item name, value (with live/cached/user label), comps count and sources,
        recommendation, reasons, collapsible step log, Save and Discard.
        FR-13, FR-16, FR-42, FR-53"""
        item = self.state.item
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)
        ttk.Label(body, text=item.name, font=("TkDefaultFont", 14, "bold")).pack(anchor=tk.W)

        value = f"${item.estimated_value:,.2f}" if item.estimated_value is not None else "unknown"
        source = f" ({item.value_source.value})" if item.value_source else ""
        ttk.Label(body, text=f"Estimated value: {value}{source}", font=("TkDefaultFont", 12)).pack(anchor=tk.W, pady=(6, 0))
        if item.value_source == ValueSource.USER:                                          # FR-20
            basis = "Value entered by you (no recent sales were found)"
        else:
            basis = f"Based on {item.comps_count} recent sales from {', '.join(item.comps_sources) or 'no source'}"
        ttk.Label(body, text=basis, foreground="gray").pack(anchor=tk.W)                    # FR-13
        if item.asking_price is not None:
            ttk.Label(body, text=f"Asking price: ${item.asking_price:,.2f}").pack(anchor=tk.W, pady=(6, 0))

        label, colour = RECOMMENDATION_STYLE.get(item.recommendation, ("—", "#555555"))
        banner = tk.Label(body, text=label, bg=colour, fg="white", font=("TkDefaultFont", 16, "bold"),
                          padx=14, pady=4)
        banner.pack(anchor=tk.W, pady=(12, 4))
        if item.reasons:                                                                    # FR-16
            ttk.Label(body, text=item.reasons[0], wraplength=440,
                      font=("TkDefaultFont", 11, "bold")).pack(anchor=tk.W)                 # the main reason
            for reason in item.reasons[1:]:
                ttk.Label(body, text=f"• {reason}", wraplength=440).pack(anchor=tk.W)

        ttk.Label(body, text="What the agents did", foreground="gray").pack(anchor=tk.W, pady=(12, 2))  # FR-53
        log = tk.Text(body, height=8, width=60, wrap=tk.WORD, font=("TkFixedFont", 10))
        for entry in self.state.step_log:
            log.insert(tk.END, f"{entry.time:%H:%M:%S}  {entry.agent:<13} {entry.result}\n")
        log.configure(state=tk.DISABLED)
        log.pack(fill=tk.BOTH, expand=True)

        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(buttons, text="Close", command=self.on_discard).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Save to collection", command=self.on_save).pack(side=tk.RIGHT, padx=(0, 6))

    def on_save(self) -> None:
        """controller.save_current_item(). FR-21"""
        self.destroy()
        self.controller.save_current_item()

    def on_discard(self) -> None:
        """controller.reset()."""
        self.destroy()
        self.controller.reset()
