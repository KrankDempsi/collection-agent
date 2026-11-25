"""MainWindow: the portfolio table, toolbar and status bar."""
import tkinter as tk
from tkinter import ttk

from controller.orchestrator import Orchestrator, Stage
from controller.scheduler import RevaluationScheduler
from model.agents.portfolio_tracker import ValueAlert
from model.domains.registry import DomainRegistry
from model.inventory import Inventory
from model.pipeline_state import PipelineState
from model.settings import Settings


class MainWindow(tk.Tk):
    """Opens every other window; only calls Controller methods. NFR-10"""

    COLUMNS = {                       # column id: (heading, width)
        "name": ("Item", 300),
        "domain": ("Domain", 170),
        "status": ("Status", 90),
        "value": ("Value", 110),
        "source": ("Source", 90),
    }

    def __init__(self, controller: Orchestrator, scheduler: RevaluationScheduler,
                 inventory: Inventory, registry: DomainRegistry, settings: Settings):
        super().__init__()
        self.controller = controller
        self.scheduler = scheduler
        self.inventory = inventory
        self.registry = registry
        self.settings = settings

        self.title("Collection Agent")
        self.geometry("900x520")
        self.minsize(700, 400)
        self.build_layout()
        self.refresh_inventory()

    def build_layout(self) -> None:
        """Toolbar: Scan, Edit, Delete, Delete All, Revalue All, Settings.
        Treeview of items (name, domain, status, value, source). Status bar: stage + total value."""
        toolbar = ttk.Frame(self, padding=8)
        toolbar.pack(side=tk.TOP, fill=tk.X)
        for label, command in [("Scan Item", self.on_scan), ("Edit", self.on_edit),
                               ("Delete", self.on_delete), ("Delete All", self.on_delete_all),
                               ("Revalue All", self.on_revalue_all), ("Settings", self.on_settings)]:
            ttk.Button(toolbar, text=label, command=command).pack(side=tk.LEFT, padx=(0, 6))

        # Status bar packed before the table so it stays pinned to the bottom.
        status_bar = ttk.Frame(self, padding=(8, 6))
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_var = tk.StringVar(value="Ready")
        self.total_var = tk.StringVar(value="Total value: $0.00")
        ttk.Label(status_bar, textvariable=self.status_var).pack(side=tk.LEFT)
        ttk.Label(status_bar, textvariable=self.total_var).pack(side=tk.RIGHT)

        table_frame = ttk.Frame(self, padding=(8, 0))
        table_frame.pack(fill=tk.BOTH, expand=True)
        self.table = ttk.Treeview(table_frame, columns=list(self.COLUMNS),
                                  show="headings", selectmode="browse")
        for col, (heading, width) in self.COLUMNS.items():
            self.table.heading(col, text=heading)
            self.table.column(col, width=width, anchor=tk.W if col == "name" else tk.CENTER)
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.table.bind("<Double-1>", self.on_item_double_click)

    def refresh_inventory(self) -> None:
        """Reload rows and the total value. FR-22"""
        self.table.delete(*self.table.get_children())
        for item in self.inventory.all() or []:
            value = f"${item.estimated_value:,.2f}" if item.estimated_value is not None else "-"
            source = item.value_source.value if item.value_source else "-"
            self.table.insert("", tk.END, iid=item.item_id, values=(
                item.name, item.domain.replace("_", " ").title(),
                item.status.value, value, source))
        total = self.inventory.total_value() or 0.0
        self.total_var.set(f"Total value: ${total:,.2f}")

    def _not_built(self, feature: str) -> None:
        """Placeholder for buttons whose feature comes in a later step."""
        self.status_var.set(f"{feature} isn't built yet")

    def on_scan(self) -> None:
        """Open ScanDialog. UC-1"""
        self._not_built("Scan")

    def on_edit(self) -> None:
        """Open EditItemDialog for the selected item. FR-24"""
        self._not_built("Edit")

    def on_delete(self) -> None:
        """Confirm, then delete the selected item. FR-25"""
        self._not_built("Delete")

    def on_delete_all(self) -> None:
        """Confirm pop-up, then delete the whole portfolio. FR-26"""
        self._not_built("Delete All")

    def on_revalue_all(self) -> None:
        """scheduler.run_now(). FR-27"""
        self._not_built("Revalue All")

    def on_settings(self) -> None:
        """Open SettingsDialog. UC-12"""
        self._not_built("Settings")

    def on_item_double_click(self, event) -> None:
        """Open ItemDetailsWindow. UC-11"""
        self._not_built("Item details")

    def on_stage_changed(self, stage: Stage, state: PipelineState | None) -> None:
        """Listener: open ClarifyDialog, ConfirmDialog, NoDataDialog, ResultDialog,
        or an error box, depending on the stage. Update the status bar."""
        pass

    def on_alerts(self, alerts: list[ValueAlert]) -> None:
        """Called from the scheduler thread: hop to the GUI thread with after(), open AlertDialog. FR-28"""
        pass