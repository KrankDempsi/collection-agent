"""ResultDialog: value, recommendation, reasons and step log. UC-5"""
import tkinter as tk
from tkinter import ttk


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
        ttk.Label(body, text=f"Based on {item.comps_count} recent sales from {', '.join(item.comps_sources) or 'no source'}",
                  foreground="gray").pack(anchor=tk.W)                                      # FR-13
        if item.asking_price is not None:
            ttk.Label(body, text=f"Asking price: ${item.asking_price:,.2f}").pack(anchor=tk.W, pady=(6, 0))

        rec = item.recommendation.value.replace("_", " ").upper() if item.recommendation else "—"
        ttk.Label(body, text=f"Recommendation: {rec}", font=("TkDefaultFont", 12, "bold")).pack(anchor=tk.W, pady=(10, 0))
        for reason in item.reasons:                                                         # FR-16
            ttk.Label(body, text=f"• {reason}", wraplength=420).pack(anchor=tk.W)

        ttk.Label(body, text="What the agents did", foreground="gray").pack(anchor=tk.W, pady=(12, 2))  # FR-53
        log = tk.Text(body, height=8, width=60, wrap=tk.WORD, font=("TkFixedFont", 10))
        for entry in self.state.step_log:
            log.insert(tk.END, f"{entry.time:%H:%M:%S}  {entry.agent:<13} {entry.result}\n")
        log.configure(state=tk.DISABLED)
        log.pack(fill=tk.BOTH, expand=True)

        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X, pady=(12, 0))
        ttk.Button(buttons, text="Close", command=self.on_discard).pack(side=tk.RIGHT)
        # Saving to the collection arrives in step 6.
        ttk.Button(buttons, text="Save to collection", state=tk.DISABLED).pack(side=tk.RIGHT, padx=(0, 6))

    def on_save(self) -> None:
        """controller.save_current_item(). FR-21 (step 6)"""
        self.destroy()
        self.controller.save_current_item()

    def on_discard(self) -> None:
        """controller.reset()."""
        self.destroy()
        self.controller.reset()
