"""ClaudeWebSource: Claude searches the web for recent prices of an item (the Research Agent's live tool).

Claude decides what to search for with its built-in web search tool, reads the results, and returns
the sales it found as JSON. The app then validates every record (NFR-16) and does all the maths
itself (median, condition, BUY/PASS), so the AI finds the data and the rules decide.

Request shape follows the Claude web search tool docs (Dec 2026): tools=[{"type":
"web_search_20250305", "name": "web_search", "max_uses": N}]. Search errors come back inside a
200 response, and long searches can stop with stop_reason "pause_turn", which is continued by
sending the assistant content back.
"""
import json
import re
from datetime import date

from model.market.source import Comp, CompValidationError, MarketSource, MarketSourceError


class ClaudeWebSource(MarketSource):
    name = "web"
    MAX_PAUSE_CONTINUES = 2

    def __init__(self, model: str = "claude-sonnet-5-5", max_searches: int = 5, timeout_s: float = 90,
                 max_tokens: int = 4000, api=None):
        self.model = model
        self.max_searches = max_searches    # caps cost: each search is billed (NFR-11 spirit)
        self.timeout_s = timeout_s
        self.max_tokens = max_tokens
        self._api = api                     # tests pass a fake here (NFR-5)

    @property
    def api(self):
        if self._api is None:
            try:
                import anthropic
            except ImportError:
                raise MarketSourceError("The anthropic package isn't installed. Run: pip install anthropic")
            self._api = anthropic.Anthropic(timeout=self.timeout_s, max_retries=0)
        return self._api

    def search(self, query: dict, since: date) -> list[Comp]:
        """Ask Claude to find sales of this item since `since`; return the valid ones.
        Raises MarketSourceError on any failure so the Research Agent falls back (FR-41)."""
        user = {"role": "user", "content": self.build_prompt(query, since)}
        messages = [user]
        tools = [{"type": "web_search_20250305", "name": "web_search", "max_uses": self.max_searches}]
        try:
            for _ in range(1 + self.MAX_PAUSE_CONTINUES):
                response = self.api.messages.create(model=self.model, max_tokens=self.max_tokens,
                                                    messages=messages, tools=tools)
                if getattr(response, "stop_reason", None) != "pause_turn":
                    break
                messages = [user, {"role": "assistant", "content": response.content}]   # continue the turn
        except MarketSourceError:
            raise
        except Exception as e:
            raise MarketSourceError(f"web price search failed: {e}")

        records = self.parse_records(self._text(response))
        comps = []
        for r in records:
            try:
                comp = Comp.from_dict({**r, "source": self.name})
            except CompValidationError:
                continue                     # NFR-16: drop bad records, never use them
            if comp.date >= since:
                comps.append(comp)
        return comps

    @staticmethod
    def build_prompt(query: dict, since: date) -> str:
        item = " ".join(str(v) for v in query.values() if v)
        return (
            f"Find recent prices people actually paid (or are asking) for this collectible: {item}.\n"
            f"Search resale marketplaces and auction results (for example eBay sold listings, Grailed, "
            f"Mercari, Poshmark, PWCC, Heritage). Only include sales or listings dated on or after {since.isoformat()} "
            f"that match this exact item, not similar ones.\n"
            "Reply with JSON only: a list of up to 10 objects like "
            '{"title": "...", "price": 123.45, "date": "YYYY-MM-DD", "url": "https://..."}. '
            "Prices in US dollars as plain numbers. If you can't find any, reply with []."
        )

    @staticmethod
    def _text(response) -> str:
        """The answer text: text blocks only (search blocks and citations are skipped)."""
        return "".join(getattr(b, "text", "") for b in response.content if getattr(b, "type", None) == "text")

    @staticmethod
    def parse_records(text: str) -> list[dict]:
        """The JSON list inside Claude's answer (it may add a sentence around it)."""
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if not match:
            raise MarketSourceError("couldn't find a price list in the web search answer")
        try:
            records = json.loads(match.group())
        except json.JSONDecodeError:
            raise MarketSourceError("the web search answer wasn't valid JSON")
        if not isinstance(records, list):
            raise MarketSourceError("the web search answer wasn't a list")
        return [r for r in records if isinstance(r, dict)]
