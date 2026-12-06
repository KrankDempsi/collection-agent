"""ScanDialog: choose a photo, domain, goal and optional asking price. UC-1, UC-3"""
import tkinter as tk
from tkinter import filedialog, ttk

from model.item import Goal


class ScanDialog(tk.Toplevel):
    def __init__(self, parent, controller, registry, settings):
        super().__init__(parent)
        self.controller = controller
        self.registry = registry
        self.settings = settings
        self.title("Scan an item")
        self.resizable(False, False)
        self.transient(parent)
        self.build_layout()
        self.grab_set()

    def build_layout(self) -> None:
        """Photo picker, domain dropdown from the registry (FR-45), goal radios,
        price entry; defaults from settings (FR-39)."""
        body = ttk.Frame(self, padding=16)
        body.pack(fill=tk.BOTH, expand=True)

        ttk.Label(body, text="Photo").grid(row=0, column=0, sticky=tk.W, pady=4)
        self.photo_var = tk.StringVar()
        ttk.Entry(body, textvariable=self.photo_var, width=36).grid(row=0, column=1, sticky=tk.EW, pady=4)
        ttk.Button(body, text="Browse…", command=self.on_browse).grid(row=0, column=2, padx=(6, 0))

        ttk.Label(body, text="Hobby").grid(row=1, column=0, sticky=tk.W, pady=4)
        self._domains = {a.display_name: a.name for a in self.registry.all()}   # FR-45: every registered domain
        default = next((d for d, n in self._domains.items() if n == self.settings.default_domain),
                       next(iter(self._domains)))
        self.domain_var = tk.StringVar(value=default)
        ttk.Combobox(body, textvariable=self.domain_var, values=list(self._domains),
                     state="readonly").grid(row=1, column=1, sticky=tk.EW, pady=4)

        ttk.Label(body, text="Goal").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.goal_var = tk.StringVar(value=self.settings.default_goal.value)
        goals = ttk.Frame(body)
        goals.grid(row=2, column=1, sticky=tk.W)
        ttk.Radiobutton(goals, text="Collect (keep it)", value=Goal.COLLECT.value, variable=self.goal_var).pack(side=tk.LEFT)
        ttk.Radiobutton(goals, text="Flip (resell)", value=Goal.FLIP.value, variable=self.goal_var).pack(side=tk.LEFT, padx=(10, 0))

        ttk.Label(body, text="Asking price $").grid(row=3, column=0, sticky=tk.W, pady=4)
        self.price_var = tk.StringVar()
        ttk.Entry(body, textvariable=self.price_var, width=12).grid(row=3, column=1, sticky=tk.W, pady=4)
        ttk.Label(body, text="(optional)", foreground="gray").grid(row=3, column=1, sticky=tk.E)

        self.error_var = tk.StringVar()
        ttk.Label(body, textvariable=self.error_var, foreground="#b00020", wraplength=360).grid(
            row=4, column=0, columnspan=3, sticky=tk.W, pady=(8, 0))

        buttons = ttk.Frame(body)
        buttons.grid(row=5, column=0, columnspan=3, sticky=tk.E, pady=(12, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Scan", command=self.on_submit).pack(side=tk.RIGHT, padx=(0, 6))
        self.bind("<Return>", lambda e: self.on_submit())
        self.bind("<Escape>", lambda e: self.destroy())

    def on_browse(self) -> None:
        """File picker limited to JPG and PNG."""
        path = filedialog.askopenfilename(parent=self, title="Pick a photo",
                                          filetypes=[("Photos", "*.jpg *.jpeg *.png")])
        if path:
            self.photo_var.set(path)

    def on_submit(self) -> None:
        """controller.start_scan(...); if it returns an error, show it and stay open. FR-8, FR-9"""
        price_text = self.price_var.get().strip().lstrip("$")
        price = None
        if price_text:
            try:
                price = float(price_text)
            except ValueError:
                price = -1
            if price <= 0:
                self.error_var.set("The asking price should be a positive number, like 40 or 39.99.")
                return
        photo = self.photo_var.get().strip()
        domain = self._domains[self.domain_var.get()]
        goal = Goal(self.goal_var.get())
        self.grab_release()
        self.withdraw()                       # hide while the scan runs
        error = self.controller.start_scan(photo, domain, goal, price)
        if error:                             # FR-9: say what's wrong, let them pick again
            self.deiconify()
            self.grab_set()
            self.error_var.set(error)
            return
        self.destroy()
