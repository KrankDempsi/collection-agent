"""SettingsDialog: schedule, alert threshold, defaults, key status. UC-12"""
import tkinter as tk


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, settings, scheduler, registry):
        super().__init__(parent)
        self.settings = settings
        self.scheduler = scheduler
        self.registry = registry

    def build_layout(self) -> None:
        """Schedule radios (off/daily/weekly), threshold entry, default domain and goal,
        'LLM key found: yes/no' and 'Market key found: yes/no'. FR-37 to FR-40"""
        pass

    def on_save(self) -> None:
        """Validate, settings.save(), scheduler.restart(). FR-40"""
        pass
