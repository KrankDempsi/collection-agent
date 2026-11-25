"""MainWindow: the portfolio table, toolbar and status bar."""
import tkinter as tk

from controller.orchestrator import Orchestrator, Stage
from controller.scheduler import RevaluationScheduler
from model.agents.portfolio_tracker import ValueAlert
from model.domains.registry import DomainRegistry
from model.inventory import Inventory
from model.pipeline_state import PipelineState
from model.settings import Settings


class MainWindow(tk.Tk):
    """Opens every other window; only calls Controller methods. NFR-10"""

    def __init__(self, controller: Orchestrator, scheduler: RevaluationScheduler,
                 inventory: Inventory, registry: DomainRegistry, settings: Settings):
        super().__init__()
        self.controller = controller
        self.scheduler = scheduler
        self.inventory = inventory
        self.registry = registry
        self.settings = settings

    def build_layout(self) -> None:
        """Toolbar: Scan, Edit, Delete, Delete All, Revalue All, Settings.
        Treeview of items (name, domain, status, value, source). Status bar: stage + total value."""
        pass

    def refresh_inventory(self) -> None:
        """Reload rows and the total value. FR-22"""
        pass

    def on_scan(self) -> None:
        """Open ScanDialog. UC-1"""
        pass

    def on_edit(self) -> None:
        """Open EditItemDialog for the selected item. FR-24"""
        pass

    def on_delete(self) -> None:
        """Confirm, then delete the selected item. FR-25"""
        pass

    def on_delete_all(self) -> None:
        """Confirm pop-up, then delete the whole portfolio. FR-26"""
        pass

    def on_revalue_all(self) -> None:
        """scheduler.run_now(). FR-27"""
        pass

    def on_settings(self) -> None:
        """Open SettingsDialog. UC-12"""
        pass

    def on_item_double_click(self, event) -> None:
        """Open ItemDetailsWindow. UC-11"""
        pass

    def on_stage_changed(self, stage: Stage, state: PipelineState | None) -> None:
        """Listener: open ClarifyDialog, ConfirmDialog, NoDataDialog, ResultDialog,
        or an error box, depending on the stage. Update the status bar."""
        pass

    def on_alerts(self, alerts: list[ValueAlert]) -> None:
        """Called from the scheduler thread: hop to the GUI thread with after(), open AlertDialog. FR-28"""
        pass
