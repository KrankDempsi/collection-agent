"""Entry point: build Model, Controller and View, then start the GUI.

    python3 main.py                live Claude + live web prices when ANTHROPIC_API_KEY is set
    python3 main.py --demo         demo AI and demo prices no matter what (safe for presentations)
    python3 main.py --demo-prices  live Claude for photos, demo prices (cheaper: no web searches)
"""
import argparse
import os

from controller.orchestrator import Orchestrator
from controller.scheduler import RevaluationScheduler
from model.agents.decision import DecisionAgent
from model.agents.llm_client import ClaudeClient, DemoLLMClient
from model.agents.perception import PerceptionAgent
from model.agents.portfolio_tracker import PortfolioTrackerAgent
from model.agents.research import ResearchAgent
from model.domains.registry import DomainRegistry
from model.inventory import Inventory
from model.market.claude_web_source import ClaudeWebSource
from model.market.comps_cache import CompsCache
from model.market.mock_source import MockMarketSource
from model.settings import Settings
from view.main_window import MainWindow

DEMO_DIR = "data/demo"


def pick_modes(force_demo: bool, demo_prices: bool = False) -> tuple[bool, bool]:
    """(live AI?, live prices?). Both need ANTHROPIC_API_KEY; --demo turns both off,
    --demo-prices turns off only the web price search."""
    live_ai = not force_demo and Settings.has_llm_key()
    return live_ai, live_ai and not demo_prices


def build_app(force_demo: bool = False, demo_prices: bool = False) -> MainWindow:
    """Live services when the key is set, demo mode (canned AI + demo prices) otherwise."""
    settings = Settings.load()
    registry = DomainRegistry()
    inventory = Inventory()
    inventory.load()
    live_ai, live_prices = pick_modes(force_demo, demo_prices)

    llm = ClaudeClient() if live_ai else DemoLLMClient.from_file(os.path.join(DEMO_DIR, "llm_replies.json"))
    if live_prices:
        # The Research Agent's live tool: Claude searching the web. (EbaySource is kept for a
        # future direct eBay connection; it needs eBay developer credentials.)
        sources, cache = [ClaudeWebSource()], CompsCache()
    else:
        # Demo prices get their own cache so demo runs never touch the real one.
        sources = [MockMarketSource.from_demo_file(os.path.join(DEMO_DIR, "comps.json"))]
        cache = CompsCache(os.path.join(DEMO_DIR, "cache"))

    perception = PerceptionAgent(llm, registry)
    research = ResearchAgent(sources, cache, registry)
    decision = DecisionAgent()
    tracker = PortfolioTrackerAgent(inventory, research, decision, settings)

    controller = Orchestrator(perception, research, decision, tracker)
    scheduler = RevaluationScheduler(tracker, settings)
    window = MainWindow(controller, scheduler, inventory, registry, settings)
    mode = f"AI: {'live Claude' if live_ai else 'demo'} · Prices: {'live web search' if live_prices else 'demo'}"
    window.title(f"Collection Agent  ({mode})")
    print(f"Starting Collection Agent. {mode}")
    scheduler.on_alerts = window.on_alerts
    controller.add_listener(window.on_stage_changed)
    scheduler.start()
    return window


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collection Agent Framework")
    parser.add_argument("--demo", action="store_true", help="use demo AI and demo prices even if API keys are set")
    parser.add_argument("--demo-prices", action="store_true", help="live Claude for photos, but demo prices")
    args = parser.parse_args()
    build_app(force_demo=args.demo, demo_prices=args.demo_prices).mainloop()
