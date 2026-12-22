"""Fetch Mercado Libre Mexico pages through the Scrape.do API.

A plain request gets a 302 to an account-verification page. Through Scrape.do the
server-rendered page comes back for 1 credit. robots.txt sets no crawl delay for
generic agents; this client waits 3 seconds between requests anyway. It disallows
paging (_Desde_), so a search reads its first page only (up to 48 results).
"""

from __future__ import annotations

import os
import time
from typing import Dict, Iterable, List, Optional

import requests

from .parser import PageError, parse_product, parse_search, product_url, search_url

API_URL = "https://api.scrape.do/"
TOKEN_ENV = "SCRAPEDO_TOKEN"


class ScrapeError(RuntimeError):
    """Raised when a page cannot be fetched."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class MercadoLibreScraper:
    """Search results and product data from mercadolibre.com.mx.

    >>> ml = MercadoLibreScraper(token="YOUR_SCRAPEDO_TOKEN")
    >>> rows = ml.search("audifonos inalambricos")
    >>> item = ml.product("https://www.mercadolibre.com.mx/.../p/MLM29378214")
    """

    def __init__(self, token: Optional[str] = None, delay: float = 3.0, timeout: float = 120.0,
                 retries: int = 3, session: Optional[requests.Session] = None):
        self.token = token or os.environ.get(TOKEN_ENV, "")
        if not self.token:
            raise ValueError(f"A Scrape.do API token is required. Pass token=... or set {TOKEN_ENV}.")
        self.delay = max(0.0, delay)
        self.timeout = timeout
        self.retries = max(0, retries)
        self.session = session or requests.Session()
        self.requests = 0
        self._last = 0.0

    def fetch(self, url: str) -> str:
        """HTML of ``url`` through Scrape.do. Anything but a 200 is an error."""
        params = {"token": self.token, "url": url}
        last_error: Optional[ScrapeError] = None
        for attempt in range(self.retries + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if self._last and wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.requests += 1
            try:
                response = self.session.get(API_URL, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                last_error = ScrapeError(f"Request failed: {exc}")
            else:
                if response.status_code == 200 and response.content:
                    return response.content.decode("utf-8", errors="replace")
                last_error = ScrapeError(f"Request failed with status {response.status_code}", response.status_code)
                if 400 <= response.status_code < 500 and response.status_code != 429:
                    break
            if attempt < self.retries:
                time.sleep(2 * (attempt + 1))
        assert last_error is not None
        raise last_error

    def _parsed(self, url: str, parse):
        last: Optional[Exception] = None
        for _ in range(2):  # a rare verification page slips through; one retry
            try:
                return parse(self.fetch(url))
            except PageError as exc:
                last = exc
        raise last

    def search_page(self, query: str) -> Dict:
        """The first results page of a query or listado URL: up to 48 cards."""
        return self._parsed(search_url(query), parse_search)

    def search(self, query: str, max_rows: int = 0) -> List[Dict]:
        rows = self.search_page(query)["results"]
        return rows[:max_rows] if max_rows else rows

    def product(self, ref: str) -> Dict:
        """Product data from a /p/MLM… or articulo.mercadolibre.com.mx page."""
        return self._parsed(product_url(ref), parse_product)

    def products(self, refs: Iterable[str]) -> List[Dict]:
        return [self.product(r) for r in refs]
