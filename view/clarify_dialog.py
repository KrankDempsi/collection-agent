"""ClarifyDialog: the agent's question when confidence is low. UC-2"""
import tkinter as tk
from tkinter import ttk


class ClarifyDialog(tk.Toplevel):
    def __init__(self, parent, controller, question: str, item=None):
        super().__init__(parent)
        self.controller = controller
        self.question = question
        self.item = item
        self.title("Quick question")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        self.build_layout()
        self.grab_set()

    def build_layout(self) -> None:
        """Question label, answer entry, Submit and Cancel."""
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)
        if self.item is not None:
            ttk.Label(body, text=f"Best guess so far: {self.item.name} ({self.item.confidence:.0%} sure)",
                      foreground="gray").pack(anchor=tk.W, pady=(0, 6))
        ttk.Label(body, text=self.question, wraplength=360, font=("TkDefaultFont", 12)).pack(anchor=tk.W)
        self.answer_var = tk.StringVar()
        entry = ttk.Entry(body, textvariable=self.answer_var, width=44)
        entry.pack(fill=tk.X, pady=(8, 0))
        entry.focus_set()
        self.error_var = tk.StringVar()
        ttk.Label(body, textvariable=self.error_var, foreground="#b00020").pack(anchor=tk.W)
        buttons = ttk.Frame(body)
        buttons.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(buttons, text="Cancel scan", command=self.on_cancel).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Answer", command=self.on_submit).pack(side=tk.RIGHT, padx=(0, 6))
        self.bind("<Return>", lambda e: self.on_submit())

    def on_submit(self) -> None:
        """controller.submit_clarification(answer). FR-6"""
        answer = self.answer_var.get().strip()
        if not answer:
            self.error_var.set("Type an answer, or cancel the scan.")
            return
        self.destroy()
        self.controller.submit_clarification(answer)

    def on_cancel(self) -> None:
        """controller.cancel()."""
        self.destroy()
        self.controller.cancel()
