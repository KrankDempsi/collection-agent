"""EbaySource: live marketplace prices from the eBay Browse API."""
from datetime import date

from model.market.source import Comp, MarketSource


class EbaySource(MarketSource):
    """Searches eBay listings. Key read from the EBAY_APP_ID environment variable. NFR-13"""

    name = "ebay"
    TIMEOUT_S = 10

    def __init__(self, app_id: str | None = None):
        self.app_id = app_id

    def search(self, query: dict, since: date) -> list[Comp]:
        """Turn query into eBay keywords, call the API, map results to Comps.

        Raises MarketSourceError on HTTP error, timeout, or rate limit. FR-41
        """
        pass

    def _to_keywords(self, query: dict) -> str:
        """Join the query's attribute values into a keyword string."""
        pass
