"""Entry point: build Model, Controller and View, then start the GUI."""
import os

from controller.orchestrator import Orchestrator
from controller.scheduler import RevaluationScheduler
from model.agents.decision import DecisionAgent
from model.agents.llm_client import ClaudeClient, MockLLMClient
from model.agents.perception import PerceptionAgent
from model.agents.portfolio_tracker import PortfolioTrackerAgent
from model.agents.research import ResearchAgent
from model.domains.registry import DomainRegistry
from model.inventory import Inventory
from model.market.comps_cache import CompsCache
from model.market.ebay_source import EbaySource
from model.market.mock_source import MockMarketSource
from model.settings import Settings
from view.main_window import MainWindow


def build_app() -> MainWindow:
    """Live services when keys are set, mock mode otherwise."""
    settings = Settings.load()
    registry = DomainRegistry()
    inventory = Inventory()
    inventory.load()

    llm = ClaudeClient() if Settings.has_llm_key() else MockLLMClient()
    sources = [EbaySource(os.getenv("EBAY_APP_ID"))] if Settings.has_market_key() else [MockMarketSource()]

    perception = PerceptionAgent(llm, registry)
    research = ResearchAgent(sources, CompsCache(), registry)
    decision = DecisionAgent()
    tracker = PortfolioTrackerAgent(inventory, research, decision, settings)

    controller = Orchestrator(perception, research, decision, tracker)
    scheduler = RevaluationScheduler(tracker, settings)
    window = MainWindow(controller, scheduler, inventory, registry, settings)
    scheduler.on_alerts = window.on_alerts
    controller.add_listener(window.on_stage_changed)
    scheduler.start()
    return window


if __name__ == "__main__":
    build_app().mainloop()
