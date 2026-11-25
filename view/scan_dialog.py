"""ScanDialog: choose a photo, domain, goal and optional asking price. UC-1, UC-3"""
import tkinter as tk


class ScanDialog(tk.Toplevel):
    def __init__(self, parent, controller, registry, settings):
        super().__init__(parent)
        self.controller = controller
        self.registry = registry
        self.settings = settings

    def build_layout(self) -> None:
        """Photo picker, domain dropdown from the registry (FR-45), goal radios,
        price entry; defaults from settings (FR-39)."""
        pass

    def on_browse(self) -> None:
        """File picker limited to JPG and PNG."""
        pass

    def on_submit(self) -> None:
        """controller.start_scan(...); if it returns an error, show it and stay open. FR-8, FR-9"""
        pass
